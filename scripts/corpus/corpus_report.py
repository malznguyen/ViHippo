"""Báo cáo cuối thu thập kho: số liệu cho mục 3.1.1 và 3.1.3 của đề án. Ghi data/corpus_report.md."""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit


def jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def table(rows: list[tuple], head: tuple[str, ...]) -> list[str]:
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out + [""]


def reference_review_status(graph: list[dict]) -> str:
    """Chỉ báo đã kiểm thủ công khi toàn bộ quan hệ được xác nhận rõ ràng."""
    verified = sum(row.get("verified") is True for row in graph)
    if graph and verified == len(graph):
        return (f"{verified} quan hệ đã được học viên kiểm tra thủ công "
                "(có lượt rà soát hỗ trợ bằng AI, xem data/review/).")
    return f"{verified}/{len(graph)} quan hệ tham chiếu được đánh dấu đã kiểm thủ công; các quan hệ còn lại chưa được xác nhận."


def source_domain(url: str) -> str:
    host = (urlsplit(url).hostname or "?").lower()
    if host.endswith(".chinhphu.vn"):
        return "chinhphu.vn"
    parts = host.split(".")
    if len(parts) >= 3 and host.endswith((".edu.vn", ".udn.vn")):
        return ".".join(parts[-3:])
    return host


def longest_chain(keys: set[str], edges: dict[str, set[str]]) -> int:
    memo: dict[str, int] = {}

    def depth(k: str, stack: frozenset) -> int:
        if k in memo:
            return memo[k]
        best = 1
        for nxt in edges.get(k, ()):
            if nxt in keys and nxt not in stack:
                best = max(best, 1 + depth(nxt, stack | {k}))
        memo[k] = best
        return best

    return max((depth(k, frozenset()) for k in keys), default=0)


def affected_clauses(rows: list[dict], relations: list[dict], reference_date: str,
                     include_external: bool = False) -> set[tuple[str, int, int]]:
    """Đếm khoản xác định được, duy nhất theo văn bản, điều và khoản.

    Địa chỉ mơ hồ như «một số điều» không được quy đổi thành số khoản. Khi toàn bộ
    văn bản hết hiệu lực, chỉ đếm các khoản đánh số trong văn bản thực tế.
    """
    keys = {r["doc_key"] for r in rows}
    result: set[tuple[str, int, int]] = set()
    for rel in relations:
        if rel.get("kind") not in {"sua_doi", "bo_sung", "bai_bo"}:
            continue
        key, loc = rel.get("dst_doc_key"), rel.get("dst_loc") or ""
        if not key and include_external and rel.get("dst_external"):
            key = "external:" + rel["dst"]
        if (key not in keys and not (include_external and key and key.startswith("external:"))) or (
                rel.get("effective_from") and rel["effective_from"] > reference_date):
            continue
        article = re.search(r"\bđiều\s+(\d+)\b", loc, re.IGNORECASE)
        clause = re.search(r"\bkhoản\s+(\d+(?:\s*(?:,|và)\s*\d+)*)", loc, re.IGNORECASE)
        if article and clause:
            result.update((key, int(article[1]), int(n)) for n in re.findall(r"\d+", clause[1]))
    expired = {r["doc_key"] for r in rows if
               (r.get("het_hieu_luc_tu") and r["het_hieu_luc_tu"] <= reference_date)
               or r.get("tinh_trang_theo_nguon") == "Hết hiệu lực"}
    expired.update(g["dst_doc_key"] for g in relations if g.get("dst_doc_key") in keys
                   and g.get("kind") in {"thay_the", "bai_bo"} and not g.get("dst_loc")
                   and g.get("effective_from") and g["effective_from"] <= reference_date)
    for row in rows:
        if row["doc_key"] not in expired:
            continue
        article = None
        for line in Path(row["txt_path"]).read_text(encoding="utf-8").splitlines():
            if m := re.match(r"\s*Điều\s+(\d+)\b", line, re.IGNORECASE):
                article = int(m[1])
            elif article is not None and (m := re.match(r"\s*(\d+)\.\s+\S", line)):
                result.add((row["doc_key"], article, int(m[1])))
    return result


def comparison(man: list[dict], graph: list[dict], formats: set[str], reference_date: str) -> dict:
    rows = [r for r in man if r.get("format", r.get("file_type")) in formats]
    types = Counter({name: 0 for name in ("Quyết định", "Quy chế", "Quy định", "Hướng dẫn", "Kế hoạch",
                                          "Thông báo", "Công văn")})
    types.update(r["loai"] for r in rows)
    keys = {r["doc_key"] for r in rows}
    groups: dict[str, set[str]] = defaultdict(set)
    for r in rows:
        if r.get("role") == "member":
            groups[r["group_id"]].add(r["doc_key"])
    groups = {k: v for k, v in groups.items() if len(v) >= 3}
    relations = [g for g in graph if g.get("src_doc_key") in keys and g.get("dst_doc_key") in keys]
    edges: dict[str, set[str]] = defaultdict(set)
    changed = set()
    for g in relations:
        edges[g["dst_doc_key"]].add(g["src_doc_key"])
        if g["kind"] in ("sua_doi", "bo_sung", "thay_the", "bai_bo"):
            changed.add(g["dst_doc_key"])
    changed.update(r["doc_key"] for r in rows if r.get("het_hieu_luc_tu")
                   or r.get("tinh_trang_theo_nguon") == "Hết hiệu lực")
    temporal_groups = sum(any(g["kind"] in ("sua_doi", "bo_sung", "thay_the", "bai_bo")
                              and g["src_doc_key"] in members and g["dst_doc_key"] in members
                              for g in relations) for members in groups.values())
    including_external = [g for g in graph if g.get("src_doc_key") in keys and
                          (g.get("dst_doc_key") in keys or g.get("dst_external"))]
    temporal_external = sum(any(g["kind"] in ("sua_doi", "bo_sung", "thay_the", "bai_bo")
                                and g["src_doc_key"] in members and
                                (g.get("dst_doc_key") in members or g.get("dst_external"))
                                for g in including_external) for members in groups.values())
    with tempfile.TemporaryDirectory() as tmp:
        flat = Path(tmp)
        for r in rows:
            path = Path(r["txt_path"])
            shutil.copyfile(path, flat / f"{r['group_id']}__{path.name}")
        from vihippo.corpus import load_corpus

        passages = len(load_corpus(flat, reference_date=reference_date).passages)
    return {"documents": len(rows), "passages": passages, "groups": len(groups), "temporal": temporal_groups,
            "chains": sum(longest_chain(members, edges) >= 3 for members in groups.values()),
            "affected": len(changed), "affected_clauses": len(affected_clauses(rows, relations, reference_date)),
            "temporal_external": temporal_external,
            "affected_clauses_external": len(affected_clauses(rows, including_external, reference_date, True)),
            "types": types,
            "schools": Counter(r["co_quan"] for r in rows),
            "distractors": sum(r.get("role") == "distractor" for r in rows)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=Path, default=Path("data"))
    ap.add_argument("--flat", type=Path, default=Path("data/corpus_flat"))
    ap.add_argument("--reference-date", default="2026-12-02")
    ap.add_argument("--include-formats", default="docx,pdf,html,doc-converted")
    ap.add_argument("--out", type=Path, default=Path("data/corpus_report.md"))
    a = ap.parse_args(argv)
    all_man = jl(a.data / "corpus_manifest.jsonl")
    formats = {x.strip() for x in a.include_formats.split(",")}
    if not formats or not formats <= {"docx", "pdf", "html", "doc-converted"}:
        ap.error("--include-formats chỉ nhận docx,pdf,html,doc-converted")
    man = [r for r in all_man if r.get("format", r.get("file_type")) in formats]
    rej = jl(a.data / "corpus_rejected.jsonl")
    graph = jl(a.data / "reference_graph.jsonl")
    n = len(man)
    by_group = defaultdict(list)
    for r in man:
        if r.get("role") != "distractor":
            by_group[r["group_id"]].append(r)
    n_distr = sum(1 for r in man if r.get("role") == "distractor")
    L = ["# Báo cáo thu thập kho văn bản hành chính thật", "",
         (f"Ngày tham chiếu: {a.reference_date}. Tổng: **{n} văn bản đạt**, {len(by_group)} nhóm, "
         f"{len(rej)} lượt xử lý bị từ chối."), ""]
    plain = comparison(all_man, graph, {"docx", "pdf"}, a.reference_date)
    included = comparison(all_man, graph, formats, a.reference_date)
    def distribution(counter: Counter, total: int) -> str:
        return "; ".join(f"{k}: {v} ({v / max(total, 1):.1%})" for k, v in counter.most_common())

    L += ["## So sánh theo định dạng", ""]
    L += table([(label, plain[key], included[key]) for label, key in (
        ("Văn bản", "documents"), ("Đoạn theo load_corpus", "passages"), ("Nhóm", "groups"),
        ("Nhóm có quan hệ thay đổi hiệu lực", "temporal"), ("Nhóm có chuỗi ≥ 3 văn bản", "chains"),
        ("Khoản chịu ảnh hưởng hiệu lực (chỉ số chính)", "affected_clauses"),
        ("Văn bản chịu ảnh hưởng hiệu lực (chỉ số bổ trợ)", "affected"))] + [
        ("Văn bản nhiễu", f"{plain['distractors']}/{plain['documents']} ({plain['distractors'] / max(plain['documents'], 1):.1%})",
         f"{included['distractors']}/{included['documents']} ({included['distractors'] / max(included['documents'], 1):.1%})"),
        ("Loại văn bản", distribution(plain["types"], plain["documents"]),
         distribution(included["types"], included["documents"])),
        ("Cơ quan", distribution(plain["schools"], plain["documents"]),
         distribution(included["schools"], included["documents"]))],
        ("Chỉ số", "Chỉ DOCX/PDF", "Kể cả HTML + DOC chuyển đổi" if formats == {
            "docx", "pdf", "html", "doc-converted"} else f"Theo --include-formats ({a.include_formats})"))
    L += ["## Hiệu lực: nút ngoài kho", ""]
    L += table([("Nhóm có quan hệ thay đổi hiệu lực", included["temporal"], included["temporal_external"]),
                ("Khoản xác định chịu ảnh hưởng", included["affected_clauses"],
                 included["affected_clauses_external"])], ("Chỉ số", "Chỉ trong kho", "Kể cả ngoài kho"))
    L += ["Khoản ngoài kho chỉ tính khi quan hệ ghi rõ điều và khoản; không suy đoán nội dung văn bản ngoài kho.", ""]
    L += [reference_review_status(graph), "",
          ("Số khoản chịu ảnh hưởng hiệu lực là chỉ số chính; số văn bản chịu ảnh hưởng là chỉ số bổ trợ. "
           "Khoản được khử trùng theo văn bản, điều, khoản; "
           "chỉ đếm địa chỉ xác định trong đồ thị hoặc khoản đánh số của văn bản hết hiệu lực tại ngày tham chiếu. "
           "Địa chỉ mơ hồ không được tính; cột chỉ trong kho không tính văn bản ngoài kho. "
           "Số khoản không cộng trực tiếp với số văn bản. "
           "Chuỗi ≥ 3 có thể gồm các quan hệ dẫn chiếu hoặc căn cứ."), "",
          (f"Định dạng trong cột tổng: "
           f"{distribution(Counter(r.get('format', r.get('file_type', '?')) for r in man), len(man))}."), ""]
    missing_types = [k for k, v in included["types"].items() if not v]
    max_type = max(included["types"].values(), default=0)
    extra_for_balance = max(math.ceil(max_type / 0.4) - included["documents"], 0)
    L += ["## Khoảng cách tới mục tiêu", "",
          (f"- Văn bản: còn thiếu ít nhất {max(250 - included['documents'], 0)} để đạt ngưỡng 250; "
           f"vượt ngưỡng 320 là {max(included['documents'] - 320, 0)}."),
          f"- Nhóm: còn thiếu ít nhất {max(20 - included['groups'], 0)} để đạt 20 nhóm.",
          (f"- Nhóm có quan hệ thay đổi hiệu lực: còn thiếu ít nhất {max(10 - included['temporal'], 0)} "
           "để đạt 10 nhóm."),
          (f"- Văn bản chịu ảnh hưởng hiệu lực: còn thiếu ít nhất {max(30 - included['affected'], 0)} "
           "để đạt 30."),
          (f"- Nhóm có chuỗi ≥ 3 văn bản: còn thiếu {max(15 - included['chains'], 0)} so với mốc tham khảo 15."),
          f"- Loại chưa có: {', '.join(missing_types) if missing_types else 'không có'}.",
          (f"- Cân bằng loại: cần thêm ít nhất {extra_for_balance} văn bản thuộc loại khác để loại phổ biến nhất "
           "không vượt 40%, nếu số của loại đó không tăng."), ""]
    L += ["## Quy tắc thu thập và gom nhóm (cho mục 3.1.1)", "",
          ("- Phạm vi: 7 loại văn bản hành chính theo Điều 7 Nghị định 30/2020/NĐ-CP; không thu văn bản QPPL (ghi "
          "`external_refs.jsonl`); nguồn là vanban.chinhphu.vn (số ký hiệu không có năm) và trang .edu.vn của trường "
          "(kể cả trang khoa, phòng ban); không dùng trang tổng hợp bên thứ ba."),
          ("- PDF phải có lớp chữ (≥ 300 ký tự/trang, ≥ 80% trang có chữ); DOCX, HTML và DOC đã chuyển đổi cũng phải "
          "đạt các kiểm tra phù hợp, không vỡ mã TCVN3/VNI, có thể thức "
          "(Số, ngày, tên loại). Không OCR. Bản chưa ghi số/ngày chỉ nhận khi số/ngày lấy được từ chính tệp hoặc từ "
          "nguồn chính thức kiểm chứng được (ghi ở `so_ngay_nguon`)."),
          ("- Nhóm hợp lệ: ≥ 3 văn bản liên thông qua bất kỳ quan hệ trong kho (ban hành kèm theo, sửa đổi, bổ sung, "
          "thay thế, bãi bỏ, căn cứ, dẫn chiếu), role `member`."),
          ("- Văn bản nhiễu (`role: distractor`): văn bản đơn lẻ đã đạt kiểm tra, tối đa 40% kho; ưu tiên loại văn bản "
          "hiếm rồi văn bản mới. Phần dư bị loại. Câu hỏi chỉ sinh từ nhóm; văn bản nhiễu tăng độ khó truy xuất theo thiết lập distractor của HotpotQA/MuSiQue."),
          "- Phụ lục và biểu mẫu tách sang `appendix/`, không đưa vào `corpus_flat`.", "",
          (f"Kho: {n - n_distr} văn bản thành viên nhóm + {n_distr} văn bản nhiễu "
          f"({n_distr / max(n, 1):.0%})."), ""]
    loai = Counter(r["loai"] for r in man)
    L += ["## Theo loại văn bản", ""] + table([(k, v, f"{v / max(n, 1):.0%}") for k, v in loai.most_common()],
                                               ("loại", "số văn bản", "tỉ lệ"))
    src = Counter(source_domain(r["file_url"]) for r in man)
    school = Counter(r["co_quan"] for r in man)
    L += ["## Theo cơ quan ban hành", ""] + table(school.most_common(), ("cơ quan", "số văn bản"))
    L += ["## Theo tên miền nguồn", ""] + table(src.most_common(), ("tên miền", "số văn bản"))
    attempts: dict[str, set[str]] = defaultdict(set)
    accepted: dict[str, set[str]] = defaultdict(set)
    for r in man:
        url = r["file_url"]
        attempts[source_domain(url)].add(url)
        accepted[source_domain(url)].add(url)
    for r in rej:
        url = r["url"]
        attempts[source_domain(url)].add(url)
    rates = [(domain, len(accepted[domain]), len(urls), f"{len(accepted[domain]) / len(urls):.1%}")
             for domain, urls in sorted(attempts.items(), key=lambda item: (-len(item[1]), item[0]))]
    L += ["## Tỉ lệ theo tên miền trường", "",
          ("Mẫu là các URL đã xử lý, không phải mẫu ngẫu nhiên. Một tệp có ít nhất một phần được giữ được tính là "
           "đạt; các phần khác của cùng tệp vẫn có thể bị từ chối."), ""]
    L += table(rates, ("tên miền", "tệp có phần được giữ", "tệp đã xử lý", "tỉ lệ"))
    year = Counter((r["ngay_ban_hanh"] or "?")[:4] for r in man)
    L += ["## Theo năm ban hành", ""] + table(sorted(year.items()), ("năm", "số văn bản"))
    # hiệu lực
    superseded, amended = set(), set()
    edges: dict[str, set[str]] = defaultdict(set)
    for g in graph:
        s, d = g.get("src_doc_key"), g.get("dst_doc_key")
        if not (s and d):
            continue
        edges[d].add(s)  # chiều thời gian: văn bản gốc -> văn bản tác động
        if g["kind"] in ("thay_the", "bai_bo"):
            superseded.add(d)
        elif g["kind"] in ("sua_doi", "bo_sung"):
            amended.add(d)
    expired_src = {r["doc_key"] for r in man if r.get("het_hieu_luc_tu") or r["tinh_trang_theo_nguon"] == "Hết hiệu lực"}
    hl = superseded | amended | expired_src
    L += ["## Hiệu lực", "",
          (f"- Chỉ số chính: **{included['affected_clauses']} khoản chịu ảnh hưởng hiệu lực trong kho**; "
           f"**{included['affected_clauses_external']} khoản** khi kể cả địa chỉ xác định ngoài kho "
           f"(ngày tham chiếu {a.reference_date})."),
          (f"- Chỉ số bổ trợ: văn bản đã hết hiệu lực hoặc có khoản bị sửa/bãi bỏ/thay thế (theo đồ thị tham chiếu và nguồn): **{len(hl)}** "
          f"(bị thay thế/bãi bỏ {len(superseded)}, có khoản bị sửa đổi/bổ sung {len(amended - superseded)}, "
          f"nguồn ghi hết hiệu lực {len(expired_src)}). Mục tiêu ≥ 30."), ""]
    chain = Counter()
    for g, rows in by_group.items():
        chain[longest_chain({r["doc_key"] for r in rows}, edges)] += 1
    L += ["## Nhóm: kích thước và độ dài chuỗi quan hệ", "",
          f"- Số nhóm: {len(by_group)} (mục tiêu 25–40; yêu cầu đã duyệt ≥ 20).",
          (f"- Nhóm ≥ 4 văn bản: {sum(1 for v in by_group.values() if len(v) >= 4)}; ≥ 3 văn bản: "
          f"{sum(1 for v in by_group.values() if len(v) >= 3)}."),
          f"- Nhóm có chuỗi ≥ 3 văn bản nối tiếp: {sum(v for k, v in chain.items() if k >= 3)} (mục tiêu ≥ 15).", ""]
    L += table(sorted(chain.items()), ("độ dài chuỗi dài nhất", "số nhóm"))
    L += table(sorted(((g, len(v)) for g, v in by_group.items()), key=lambda x: -x[1]), ("group_id", "số văn bản"))
    reasons = Counter()
    for r in rej:
        t = r["reason"]
        key = ("ảnh quét" if "ảnh quét" in t else "vỡ mã font" if "vỡ mã" in t else ".doc cũ" if ".doc" in t else
               "dữ liệu cá nhân" if "cá nhân" in t else "trùng" if "trùng" in t else
               "bản chưa ghi số/ngày (không có nguồn bổ sung)" if "thiếu dòng 'Số" in t or "thiếu ngày" in t else
               "trang có chữ quá ít" if "số trang có chữ" in t or "ký tự/trang" in t else
               "cô lập (không thuộc nhóm ≥ 3)" if "cô lập" in t else "không tải được" if "không tải được" in t else
               "dự thảo" if "DỰ THẢO" in t else "khác")
        reasons[key] += 1
    L += ["## Lượt xử lý bị từ chối theo lý do", "",
          "Một tệp có thể sinh nhiều văn bản; một phần bị từ chối trong khi phần khác được giữ.", ""]
    L += table(reasons.most_common(), ("lý do", "số lượt"))
    nguon = Counter(r["so_ngay_nguon"].split(":")[0] for r in man)
    L += ["## Nguồn của số/ngày ban hành", ""] + table(nguon.most_common(), ("nguồn", "số văn bản"))
    miss = [r["doc_key"] for r in man if r["missing_pages"]]
    app = sum(1 for r in man if r["has_appendix"])
    L += [f"- Văn bản có phụ lục tách riêng: {app}; văn bản có trang ảnh bị bỏ (missing_pages): {len(miss)}.", ""]
    # parser
    fails = ["0 đoạn", "thiếu Số", "không có ngày", "không có hiệu lực"]
    bad: dict[str, list[str]] = {f: [] for f in fails}
    if a.flat.exists():
        from vihippo.corpus import load_corpus

        temporary = None
        flat = a.flat
        if len(man) != len(all_man):
            temporary = tempfile.TemporaryDirectory()
            flat = Path(temporary.name)
            for r in man:
                path = Path(r["txt_path"])
                shutil.copyfile(path, flat / f"{r['group_id']}__{path.name}")
        parsed = load_corpus(flat, reference_date=a.reference_date)
        for d in parsed.docs.values():
            if d.external:
                continue
            if not d.passages:
                bad["0 đoạn"].append(d.file)
            if not d.so:
                bad["thiếu Số"].append(d.file)
            if not d.ngay_ban_hanh:
                bad["không có ngày"].append(d.file)
        L += ["## Văn bản parser tách lỗi (vihippo.corpus.load_corpus)", "",
              "Kiểm tra sau khi kế thừa số và ngày từ quyết định ban hành xác định được.", ""]
        L += [f"- {k}: {len(v)}" + (": " + ", ".join(v) if v else "")
              for k, v in bad.items() if k != "không có hiệu lực"] + [""]
        if temporary:
            temporary.cleanup()
    notes = a.data / "corpus_report_notes.md"
    if notes.exists():
        L += [notes.read_text(encoding="utf-8").strip(), ""]
    a.out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"ghi {a.out}: {n} văn bản, {len(by_group)} nhóm")
    return 0


if __name__ == "__main__":
    sys.exit(main())

