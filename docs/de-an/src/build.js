const fs = require('fs');
const path = require('path');
const D = require('docx');
const { Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell,
  WidthType, BorderStyle, ShadingType, ImageRun, PageBreak, Header, PageNumber, NumberFormat,
  TableOfContents, TabStopType, LevelFormat, VerticalAlign } = D;

const DIR = __dirname;
const FONT = 'Times New Roman';
const TEXT_W = 8787; // 15,5 cm
const cm = (x) => Math.round(x * 567);

// ---------------- references ----------------
const refs = JSON.parse(fs.readFileSync(path.join(DIR, 'refs.json'), 'utf8'));
const order = [...refs.vi, ...refs.en];
const refNum = {}; order.forEach(([k], i) => { refNum[k] = i + 1; });

function citeReplace(s) {
  return s.replace(/\[(@[^\]]+)\]/g, (m, inner) => {
    const nums = inner.split(';').map(x => x.trim().replace(/^@/, '')).map(k => {
      if (!refNum[k]) throw new Error('missing ref ' + k); return refNum[k];
    });
    return '[' + nums.join(', ') + ']';
  });
}

// inline: **b**, *i*, [[placeholder]]
function runs(text, base = {}) {
  text = citeReplace(text);
  const out = [];
  const re = /(\[\[[\s\S]*?\]\]|\*\*[^*]+\*\*|\*[^*]+\*)/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), font: FONT, ...base }));
    const t = m[0];
    if (t.startsWith('[[')) out.push(new TextRun({ text: '[' + t.slice(2, -2) + ']', font: FONT, ...base, highlight: 'yellow' }));
    else if (t.startsWith('**')) out.push(new TextRun({ text: t.slice(2, -2), font: FONT, ...base, bold: true }));
    else out.push(new TextRun({ text: t.slice(1, -1), font: FONT, ...base, italics: true }));
    last = m.index + t.length;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), font: FONT, ...base }));
  return out;
}

const tableCaptions = [], figCaptions = [];

function body(text) {
  return new Paragraph({ children: runs(text), alignment: AlignmentType.JUSTIFIED, indent: { firstLine: cm(1) } });
}

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}

function colWidths(rows) {
  const n = rows[0].length;
  const len = Array(n).fill(4);
  rows.forEach(r => r.forEach((c, i) => { len[i] = Math.max(len[i], Math.min(c.length, 60)); }));
  const sqrtLen = len.map(x => Math.sqrt(x));
  const tot = sqrtLen.reduce((a, b) => a + b, 0);
  let w = sqrtLen.map(x => Math.max(900, Math.round(TEXT_W * x / tot)));
  const s = w.reduce((a, b) => a + b, 0); w = w.map(x => Math.round(x * TEXT_W / s));
  w[n - 1] += TEXT_W - w.reduce((a, b) => a + b, 0);
  return w;
}

const border = { style: BorderStyle.SINGLE, size: 4, color: '000000' };
const borders = { top: border, bottom: border, left: border, right: border };

function makeTable(lines, align) {
  const rows = lines.filter(l => !/^\|\s*-/.test(l)).map(l => l.trim().replace(/^\||\|$/g, '').split('|').map(c => c.trim()));
  const numeric = lines[1] ? lines[1].trim().replace(/^\||\|$/g, '').split('|').map(c => c.trim().endsWith(':')) : [];
  const widths = colWidths(rows);
  return new Table({
    width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: widths,
    rows: rows.map((r, ri) => new TableRow({
      tableHeader: ri === 0,
      children: r.map((c, ci) => new TableCell({
        width: { size: widths[ci], type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER,
        shading: ri === 0 ? { type: ShadingType.CLEAR, fill: 'E7E6E6', color: 'auto' } : undefined,
        margins: { top: 40, bottom: 40, left: 80, right: 80 },
        children: [new Paragraph({
          spacing: { before: 0, after: 0, line: 276 },
          alignment: ri === 0 ? AlignmentType.CENTER : (numeric[ci] ? AlignmentType.RIGHT : AlignmentType.LEFT),
          children: runs(c, { size: 24, bold: ri === 0 }),
        })],
      })),
    })),
  });
}

function caption(text, style) {
  const m = text.match(/^((?:Bảng|Hình|Thuật toán) [A-Z0-9]+\.\d+\.)\s*(.*)$/);
  const kids = m ? [new TextRun({ text: m[1] + ' ', font: FONT, bold: true }), ...runs(m[2])] : runs(text);
  return new Paragraph({ style, alignment: AlignmentType.CENTER, keepNext: style === 'BangCaption', children: kids });
}

function heading(line) {
  if (line.startsWith('#! ')) return new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, children: runs(line.slice(3)) });
  const lvl = line.match(/^#+/)[0].length; const t = line.slice(lvl + 1);
  const H = [null, HeadingLevel.HEADING_1, HeadingLevel.HEADING_2, HeadingLevel.HEADING_3, HeadingLevel.HEADING_4][lvl];
  if (lvl === 1) {
    // "CHƯƠNG n - TÊN": hai dòng
    const m = t.match(/^(CHƯƠNG \d+) - (.*)$/);
    if (m) return new Paragraph({ heading: H, pageBreakBefore: true, children: [new TextRun({ text: m[1] + ' - ' + m[2], font: FONT })] });
  }
  if (/^KẾT LUẬN CHƯƠNG/.test(t)) return new Paragraph({ heading: HeadingLevel.HEADING_2, children: runs(t) });
  return new Paragraph({ heading: H, children: runs(t) });
}

function parse(file) {
  const L = fs.readFileSync(path.join(DIR, file), 'utf8').split('\n');
  const out = [];
  for (let i = 0; i < L.length; i++) {
    const line = L[i];
    if (!line.trim()) continue;
    if (/^#/.test(line)) { out.push(heading(line)); continue; }
    if (line.startsWith('TABLE: ')) {
      const cap = line.slice(7); tableCaptions.push(cap);
      out.push(caption(cap, 'BangCaption'));
      const tl = []; while (i + 1 < L.length && L[i + 1].startsWith('|')) tl.push(L[++i]);
      out.push(makeTable(tl));
      out.push(new Paragraph({ spacing: { before: 0, after: 0 }, children: [] }));
      continue;
    }
    if (line.startsWith('FIG: ')) {
      const [f, cap] = line.slice(5).split(' | '); figCaptions.push(cap);
      if (f === 'placeholder') {
        out.push(new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: '[ẢNH CHỤP GIAO DIỆN – CHỜ CHÈN]', font: FONT, highlight: 'yellow' })] }));
      } else {
        const fp = path.join(DIR, 'fig', f); const s = pngSize(fp);
        const maxW = 15 * 37.8, maxH = 17 * 37.8; let w = maxW, h = s.h * maxW / s.w;
        if (h > maxH) { h = maxH; w = s.w * maxH / s.h; }
        out.push(new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 0, line: 240, lineRule: D.LineRuleType.AUTO }, children: [new ImageRun({ type: 'png', data: fs.readFileSync(fp), transformation: { width: Math.round(w), height: Math.round(h) } })] }));
      }
      out.push(caption(cap, 'HinhCaption'));
      continue;
    }
    if (line.startsWith('EQ: ')) {
      const [eq, num] = line.slice(4).split(' | ');
      out.push(new Paragraph({ tabStops: [{ type: TabStopType.CENTER, position: Math.round(TEXT_W / 2) }, { type: TabStopType.RIGHT, position: TEXT_W }],
        children: [new TextRun({ text: '\t', font: FONT }), ...runs(eq, { italics: true }), new TextRun({ text: '\t' + num, font: FONT })] }));
      continue;
    }
    if (line.startsWith('ALGO: ')) {
      const cap = line.slice(6); const steps = [];
      while (i + 1 < L.length && L[i + 1].trim()) steps.push(L[++i]);
      const paras = [new Paragraph({ spacing: { before: 0, after: 60, line: 276 }, children: [new TextRun({ text: cap, font: FONT, bold: true, size: 26 })] }),
        ...steps.map(s => new Paragraph({ spacing: { before: 0, after: 0, line: 276 }, indent: /^\d/.test(s) ? { left: 300, hanging: 300 } : undefined, children: runs(s, { size: 26 }) }))];
      out.push(new Table({ width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: [TEXT_W],
        rows: [new TableRow({ children: [new TableCell({ width: { size: TEXT_W, type: WidthType.DXA }, borders: { top: { style: BorderStyle.SINGLE, size: 8, color: '000000' }, bottom: { style: BorderStyle.SINGLE, size: 8, color: '000000' }, left: { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' }, right: { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' } }, margins: { top: 80, bottom: 80, left: 80, right: 80 }, children: paras })] })] }));
      out.push(new Paragraph({ spacing: { before: 0, after: 0 }, children: [] }));
      continue;
    }
    if (/^- /.test(line)) { out.push(new Paragraph({ numbering: { reference: 'dash', level: 0 }, alignment: AlignmentType.JUSTIFIED, children: runs(line.slice(2)) })); continue; }
    if (/^Nguồn: /.test(line)) { out.push(new Paragraph({ alignment: AlignmentType.LEFT, children: runs(line, { italics: true, size: 26 }) })); continue; }
    if (/^\[\[/.test(line)) { out.push(new Paragraph({ alignment: AlignmentType.LEFT, children: runs(line) })); continue; }
    out.push(body(line));
  }
  return out;
}

// --------------- front matter ---------------
const C = (t, o = {}) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 0 }, children: runs(t, o) });
const gap = (n) => Array.from({ length: n }, () => new Paragraph({ spacing: { before: 0, after: 0 }, children: [] }));
const TITLE = 'NGHIÊN CỨU PHƯƠNG PHÁP TRUY XUẤT ĐA BƯỚC TRÊN ĐỒ THỊ TRI THỨC VĂN BẢN HÀNH CHÍNH TIẾNG VIỆT DỰA TRÊN HIPPORAG';

const LOGO = fs.readFileSync(path.join(DIR, 'fig', 'logo_haui.png'));
const logo = (sz) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 120 }, children: [new ImageRun({ type: 'png', data: LOGO, transformation: { width: sz, height: sz } })] });
const CC = (t, o = {}, sp = {}) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 0, line: 276, lineRule: D.LineRuleType.AUTO, ...sp }, children: runs(t, { size: 28, ...o }) });
const sp = (n) => Array.from({ length: n }, () => new Paragraph({ spacing: { before: 0, after: 0, line: 276, lineRule: D.LineRuleType.AUTO }, children: [] }));
const B = { style: BorderStyle.SINGLE, size: 12, color: '000000' };
const NB = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
const SPINE = 850, MAIN = TEXT_W - SPINE;
const spineCell = (t, h) => new TableCell({
  width: { size: SPINE, type: WidthType.DXA }, borders: { top: B, bottom: B, left: B, right: B },
  textDirection: D.TextDirection.BOTTOM_TO_TOP_LEFT_TO_RIGHT, verticalAlign: VerticalAlign.CENTER,
  margins: { left: 60, right: 60 },
  children: [new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 0 }, children: [new TextRun({ text: t, font: FONT, size: 24, bold: true })] })],
});
const mainKids = [
  ...sp(1), CC('BỘ CÔNG THƯƠNG'), CC('ĐẠI HỌC CÔNG NGHIỆP HÀ NỘI', { bold: true }),
  logo(110), ...sp(2),
  CC('NGUYỄN TRƯỜNG GIANG', { bold: true, size: 32 }), ...sp(3),
  CC('NGHIÊN CỨU PHƯƠNG PHÁP TRUY XUẤT ĐA BƯỚC TRÊN ĐỒ THỊ TRI THỨC VĂN BẢN HÀNH CHÍNH TIẾNG VIỆT DỰA TRÊN HIPPORAG', { bold: true, size: 32 }, { line: 360 }),
  ...sp(4), CC('ĐỀ ÁN TỐT NGHIỆP THẠC SĨ HỆ THỐNG THÔNG TIN'), ...sp(5), CC('Hà Nội – 2027'),
];
const cover = [new Table({
  width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: [SPINE, MAIN],
  rows: [
    new TableRow({ height: { value: 5200, rule: D.HeightRule.EXACT }, children: [spineCell('NGUYỄN TRƯỜNG GIANG', 5200),
      new TableCell({ rowSpan: 3, width: { size: MAIN, type: WidthType.DXA }, borders: { top: B, bottom: B, left: B, right: B }, margins: { left: 200, right: 200 }, children: mainKids })] }),
    new TableRow({ height: { value: 5000, rule: D.HeightRule.EXACT }, children: [spineCell('HỆ THỐNG THÔNG TIN', 5000)] }),
    new TableRow({ height: { value: 2300, rule: D.HeightRule.EXACT }, children: [spineCell('2027', 2300)] }),
  ],
})];
const subKids = [
  ...sp(1), CC('BỘ CÔNG THƯƠNG'), CC('ĐẠI HỌC CÔNG NGHIỆP HÀ NỘI', { bold: true }),
  logo(100), ...sp(1),
  CC('NGUYỄN TRƯỜNG GIANG', { bold: true }), ...sp(2),
  CC('NGHIÊN CỨU PHƯƠNG PHÁP TRUY XUẤT ĐA BƯỚC TRÊN ĐỒ THỊ TRI THỨC VĂN BẢN HÀNH CHÍNH TIẾNG VIỆT DỰA TRÊN HIPPORAG', { bold: true, size: 32 }, { line: 360 }),
  ...sp(1), CC('Ngành: Hệ thống thông tin'), CC('Mã số: 8480104'), ...sp(2),
  CC('ĐỀ ÁN TỐT NGHIỆP THẠC SĨ HỆ THỐNG THÔNG TIN'), ...sp(2),
  new Paragraph({ indent: { left: 3600 }, spacing: { before: 0, after: 0, line: 276, lineRule: D.LineRuleType.AUTO }, children: runs('NGƯỜI HƯỚNG DẪN:', { size: 28 }) }),
  new Paragraph({ indent: { left: 3600 }, spacing: { before: 0, after: 0, line: 276, lineRule: D.LineRuleType.AUTO }, children: runs('1. TS. Giang Thành Trung', { size: 28 }) }),
  new Paragraph({ indent: { left: 3600 }, spacing: { before: 0, after: 0, line: 276, lineRule: D.LineRuleType.AUTO }, children: runs('2. TS. Lê Nguyên Khôi', { size: 28 }) }),
  ...sp(3), CC('Hà Nội – 2027'), ...sp(1),
];
const subcover = [new Table({
  width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: [TEXT_W],
  rows: [new TableRow({ height: { value: 12600, rule: D.HeightRule.EXACT }, children: [new TableCell({ width: { size: TEXT_W, type: WidthType.DXA }, borders: { top: B, bottom: B, left: B, right: B }, margins: { left: 200, right: 200 }, children: subKids })] })],
})];
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, children: runs(t) });
const H1noToc = (t) => new Paragraph({ style: 'FrontTitle', pageBreakBefore: true, children: runs(t) });
const camdoan = [
  H1noToc('LỜI CAM ĐOAN'),
  new Paragraph({ children: runs('[[MẪU – học viên tự đọc, viết lại bằng lời của mình và ký.]]') }),
  body('Tôi xin cam đoan đề án "Nghiên cứu phương pháp truy xuất đa bước trên đồ thị tri thức văn bản hành chính tiếng Việt dựa trên HippoRAG" là công trình nghiên cứu của tôi dưới sự hướng dẫn của TS. Giang Thành Trung và TS. Lê Nguyên Khôi. Các số liệu, kết quả trong đề án là trung thực, được ghi nhận từ các lần chạy thực nghiệm và có thể tái lập theo Phụ lục A. Các tài liệu tham khảo được trích dẫn đầy đủ.'),
  ...gap(1),
  new Paragraph({ alignment: AlignmentType.RIGHT, children: runs('Hà Nội, ngày …… tháng …… năm 20…') }),
  new Paragraph({ alignment: AlignmentType.RIGHT, children: runs('Học viên', { bold: true }) }), ...gap(3),
  new Paragraph({ alignment: AlignmentType.RIGHT, children: runs('Nguyễn Trường Giang', { bold: true }) }),
];
const toc = [H1noToc('MỤC LỤC'), new TableOfContents('Mục lục', { hyperlink: true, headingStyleRange: '1-3' })];

const abbr = [
  ['API', 'Application Programming Interface', 'Giao diện lập trình ứng dụng'],
  ['BM25', 'Best Matching 25', 'Hàm xếp hạng BM25 theo tần suất từ'],
  ['F1', 'F1 score', 'Trung bình điều hòa của độ chính xác và độ bao phủ'],
  ['GPU', 'Graphics Processing Unit', 'Bộ xử lý đồ họa'],
  ['IDF', 'Inverse Document Frequency', 'Tần suất nghịch đảo văn bản'],
  ['JSON', 'JavaScript Object Notation', 'Định dạng dữ liệu có cấu trúc dạng văn bản'],
  ['DPR', 'Dense Passage Retrieval', 'Truy xuất đoạn văn dày'],
  ['EM', 'Exact Match', 'Độ khớp chính xác'],
  ['IRCoT', 'Interleaving Retrieval with Chain-of-Thought', 'Truy xuất xen kẽ chuỗi suy luận'],
  ['KTC', 'Confidence Interval', 'Khoảng tin cậy'],
  ['LLM', 'Large Language Model', 'Mô hình ngôn ngữ lớn'],
  ['MRR', 'Mean Reciprocal Rank', 'Thứ hạng nghịch đảo trung bình'],
  ['nDCG', 'Normalized Discounted Cumulative Gain', 'Độ lợi tích lũy chiết khấu chuẩn hóa'],
  ['NĐ-CP', '–', 'Nghị định của Chính phủ'],
  ['NFC', 'Normalization Form C', 'Dạng chuẩn hóa Unicode tổ hợp sẵn'],
  ['NER', 'Named Entity Recognition', 'Nhận diện thực thể có tên'],
  ['OCR', 'Optical Character Recognition', 'Nhận dạng ký tự quang học'],
  ['OpenIE', 'Open Information Extraction', 'Trích xuất thông tin mở'],
  ['PDF', 'Portable Document Format', 'Định dạng tài liệu di động'],
  ['PPR', 'Personalized PageRank', 'PageRank cá nhân hóa'],
  ['QĐ', '–', 'Quyết định'],
  ['RAG', 'Retrieval-Augmented Generation', 'Sinh văn bản tăng cường truy xuất'],
  ['RRF', 'Reciprocal Rank Fusion', 'Hợp nhất thứ hạng nghịch đảo'],
  ['TB', '–', 'Thông báo'],
  ['ViAdmin-MHQA', 'Vietnamese Administrative Multi-Hop Question Answering', 'Bộ dữ liệu hỏi đáp đa bước trên văn bản hành chính tiếng Việt'],
  ['ViHippoRAG', 'Vietnamese HippoRAG', 'Phương pháp truy xuất đa bước đề xuất trong đề án'],
];
const abbrLines = ['| Chữ viết tắt | Tiếng Anh | Tiếng Việt |', '|---|---|---|', ...abbr.map(r => '| ' + r.join(' | ') + ' |')];
const abbrSec = [H1noToc('DANH MỤC CÁC KÝ HIỆU VÀ CHỮ VIẾT TẮT'), makeTable(abbrLines)];
const lists = [
  H1noToc('DANH MỤC CÁC BẢNG'), new TableOfContents('Danh mục bảng', { hyperlink: true, stylesWithLevels: [new D.StyleLevel('BangCaption', 1)] }),
  H1noToc('DANH MỤC CÁC HÌNH'), new TableOfContents('Danh mục hình', { hyperlink: true, stylesWithLevels: [new D.StyleLevel('HinhCaption', 1)] }),
];

// --------------- body ---------------
const bodyKids = [...parse('modau.md'), ...parse('ch1.md'), ...parse('ch2.md'), ...parse('ch3.md'), ...parse('ketluan.md')];
const refSec = [H1('DANH MỤC TÀI LIỆU THAM KHẢO')];
const refPara = (t, n) => new Paragraph({ alignment: AlignmentType.LEFT, indent: { left: 600, hanging: 600 }, children: runs(`[${n}]\t` + t), tabStops: [{ type: TabStopType.LEFT, position: 600 }] });
refSec.push(new Paragraph({ heading: HeadingLevel.HEADING_3, children: runs('Tiếng Việt') }));
refs.vi.forEach(([k, t]) => refSec.push(refPara(t, refNum[k])));
refSec.push(new Paragraph({ heading: HeadingLevel.HEADING_3, children: runs('Tiếng Anh') }));
refs.en.forEach(([k, t]) => refSec.push(refPara(t, refNum[k])));
const appendix = parse('phuluc.md');

const header = new Header({ children: [new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 0 }, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 26 })] })] });
const page = (fmt, start) => ({
  size: { width: 11906, height: 16838 },
  margin: { top: cm(3.5), bottom: cm(3), left: cm(3.5), right: cm(2), header: cm(1.5) },
  pageNumbers: fmt ? { start, formatType: fmt } : undefined,
});

const doc = new Document({
  creator: 'Nguyễn Trường Giang', title: 'Đề án tốt nghiệp thạc sĩ – ViHippoRAG',
  features: { updateFields: true },
  styles: {
    default: { document: { run: { font: FONT, size: 28 }, paragraph: { spacing: { before: 120, after: 0, line: 360, lineRule: D.LineRuleType.AUTO } } } },
    paragraphStyles: [
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 28, bold: true, allCaps: true }, paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 0, after: 240, line: 360 }, keepNext: true, outlineLevel: 0 } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 28, bold: true }, paragraph: { spacing: { before: 240, after: 60, line: 360 }, keepNext: true, outlineLevel: 1 } },
      { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 28, bold: true }, paragraph: { spacing: { before: 180, after: 60, line: 360 }, keepNext: true, outlineLevel: 2 } },
      { id: 'Heading4', name: 'Heading 4', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 28, bold: true, italics: true }, paragraph: { spacing: { before: 120, after: 60, line: 360 }, keepNext: true, outlineLevel: 3 } },
      { id: 'FrontTitle', name: 'Front Title', basedOn: 'Normal', run: { font: FONT, size: 28, bold: true }, paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 0, after: 240 } } },
      { id: 'BangCaption', name: 'BangCaption', basedOn: 'Normal', run: { font: FONT, size: 28 }, paragraph: { spacing: { before: 180, after: 60, line: 300 }, keepNext: true } },
      { id: 'HinhCaption', name: 'HinhCaption', basedOn: 'Normal', run: { font: FONT, size: 28 }, paragraph: { spacing: { before: 60, after: 120, line: 300 } } },
    ],
  },
  numbering: { config: [{ reference: 'dash', levels: [{ level: 0, format: LevelFormat.BULLET, text: '-', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: cm(1.25), hanging: cm(0.5) } } } }] }] },
  sections: [
    { properties: { page: page() }, children: cover },
    { properties: { page: page() }, children: subcover },
    { properties: { page: page(NumberFormat.LOWER_ROMAN, 1) }, headers: { default: header }, children: [...camdoan, ...toc, ...abbrSec, ...lists] },
    { properties: { page: page(NumberFormat.DECIMAL, 1) }, headers: { default: header }, children: [...bodyKids, ...refSec, ...appendix] },
  ],
});

Packer.toBuffer(doc).then(buf => {
  fs.writeFileSync(path.join(DIR, 'out', 'De_an_ViHippoRAG_NguyenTruongGiang_draft.docx'), buf);
  console.log('tables', tableCaptions.length, 'figs', figCaptions.length);
});
