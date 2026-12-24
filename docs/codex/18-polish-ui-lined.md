# 18 – Làm lại phần nhìn của app chat cho đúng chất Lined

Giai đoạn 1 đạt phần chức năng (204 test cũ và 10 test chat đều qua). Phần giao diện **không đạt**: app dùng đúng màu và font của Lined nhưng gần như không có ngôn ngữ thiết kế của Lined. Trông như bản nháp chưa trang trí.

Nhiệm vụ: làm lại lớp giao diện của `chat_ui/`. Đây không phải chỉnh vài khoảng cách. Hãy dựng lại bố cục từng màn hình theo tài liệu này. Xong thì dừng và báo cáo; chưa làm Giai đoạn 2.

Mọi ràng buộc ở mục 2 của `docs/codex/17-app-chat-lined.md` vẫn giữ: không gọi Azure, không commit, không đụng dữ liệu nghiên cứu và `vihippo/web/`. Chỗ nào về giao diện mà hai tài liệu khác nhau thì theo tài liệu này.

## 1. Nhìn bản gốc trước khi viết code

Chạy trang xem component Lined thật (chỉ đọc, cổng 8791):

```powershell
node outputs/app/ui-ref/lined-ref.mjs C:/Users/admin/Desktop/Project/nguyenha.tech/Lined
```

Mở và **nhìn bằng mắt**, cả `t=light` lẫn `t=dark`:

- `http://127.0.0.1:8791/p?t=light&c=Blog02` – tiêu đề nằm giữa hai đường kẻ, khung dọc, ô ngăn bằng kẻ đôi.
- `...&c=SocialLinks01` – hàng dạng ô có mũi tên góc phải. Đây là mẫu cho câu hỏi gợi ý và nguồn trích dẫn.
- `...&c=Experience01,Metrics01` – phân cấp chữ, metadata ngăn bằng vạch dọc, nhãn mono nhỏ.
- `...&c=CodeBlockCommand,ThemeSwitcher,CopyButton,StatusButton,ShimmeringText,TocMinimap`

Ảnh có sẵn trong `outputs/app/ui-ref/`: `lined-*.jpg` là đích đến, `before-*.jpg` là hiện trạng bị trả lại.

Bundle Lined vẫn chỉ để tham khảo, không nạp vào app. Được thêm dependency `motion` nếu cần. Không thêm thư viện UI khác.

## 2. Lỗi gốc: đường kẻ không hiện

Đường kẻ là chữ ký của Lined, nhưng phần lớn đang **bị vẽ khuất sau nền**. `.screen-line-*` dùng `z-index: -1`, trong khi `App.tsx` đặt `bg-background` ở div gốc và vùng nội dung không tạo stacking context. Kết quả: 250 dòng ở trang Văn bản không có đường kẻ nào. Đã kiểm chứng: thêm `isolation: isolate` cho `main` thì đường kẻ hiện ngay.

Ngoài ra bản chép đã đổi chiều rộng `200vw` thành `100%`, nên đường kẻ không chạy vượt khỏi khung như bản gốc.

Sửa:

- Mỗi vùng (sidebar, main, viewer) có `isolation: isolate`, cắt ngang bằng `overflow-x: clip`.
- Đường kẻ chạy hết chiều rộng của **vùng chứa nó**, vượt qua hai đường dọc của khung nội dung và tạo giao điểm. Không được tràn sang vùng khác.
- Chữ không bao giờ chạm đường kẻ: thụt 16px so với đường dọc.

## 3. Khung chung

```
┌ sidebar 264 ┬──────────────── main ─────────────────┬──── viewer ─────┐
│ ViHippo     │ Tiêu đề hội thoại                     │ QĐ 1504 …    ⨯  │ 60px
├─────────────┼───┬───────────────────────────────┬───┼─────────────────┤ ← một đường liền
│             │   │                               │   │                 │
│             │   │   khung nội dung, max 48rem   │   │                 │
│             │   │   border-x line, cao hết vùng │   │                 │
└─────────────┴───┴───────────────────────────────┴───┴─────────────────┘
```

- Cả ba vùng có header cao đúng 60px, đường kẻ dưới **thẳng hàng tuyệt đối**. Hiện main không có header trên desktop, còn header của viewer trống trơn.
- Khung nội dung có hai đường dọc `line` chạy liền từ dưới header xuống hết vùng, kể cả khi nội dung ngắn.
- Composer nằm trong cùng khung, cùng mép trái phải với nội dung. Hiện composer lệch ra ngoài 16px so với cột chữ.
- Mỗi màn hình chỉ có **một** nút nền đặc. Trong chat đó là nút gửi. "Cuộc trò chuyện mới" chuyển thành nút viền.
- "Dữ liệu giả lập" chỉ xuất hiện **một lần**: nhãn mono nhỏ cạnh tên ViHippo. Bỏ ở mọi chỗ khác. Dòng hướng dẫn "Kiểm thử giả lập: thêm…" chuyển vào README của `chat_ui`, không để trong UI.

**Thang chữ**, không dùng gì ngoài thang này:

| Vai trò | Cỡ/dòng | Weight |
|---|---|---|
| Tiêu đề trang | 30/36, −0.025em | 500 |
| Câu hỏi, tiêu đề văn bản | 18/28, −0.025em | 500 |
| Câu trả lời | 16/28 | 400 |
| Nội dung văn bản | 15/26 | 400 |
| UI | 14/20 | 400 hoặc 500 |
| Metadata | 12/16 `muted-foreground`; số hiệu và ngày dùng Geist Mono | 400 |

Hiện câu hỏi, câu trả lời, trích dẫn và nút gần như cùng cỡ 14–15px, nên không có gì nổi lên trước.

## 4. Chat

**Bỏ bong bóng.** Mỗi lượt hỏi đáp là một mục có đường kẻ, giống tiêu đề "Blog" trong Blog02:

```
───┬─────────────────────────────────────────────┬───
   │ Quy định nào đã bị sửa đổi?                 │      câu hỏi 18/28, weight 500
───┼─────────────────────────────────────────────┼───
   │                                             │
   │ Văn phòng Đại học Huế tổ chức việc dán tem  │      câu trả lời 16/28
   │ bảo hiểm cho từng phôi VBCC.                │
   │                                             │
   │ Đoạn này đã bị sửa đổi.            [copy]   │      giải thích 14/20, muted
   │                                             │
   │ Nguồn                                       │      caption
───┼────┬────────────────────────────────────────┼───
   │ 1  │ Điều 4, Khoản 4              Đã sửa đổi ↗  │
   │    │ Quy định về quản lý văn bằng…             │
───┼────┴────────────────────────────────────────┼───
   │ 4 đoạn khác đã truy xuất                 ⌄  │
───┼─────────────────────────────────────────────┼───
   ╱╱╱╱╱╱╱╱╱╱╱╱ diagonal-stripes, 16px ╱╱╱╱╱╱╱╱╱╱      giữa hai lượt
```

- **Dòng nguồn** là thành phần quan trọng nhất của app, đừng để nó là một dòng chữ gạch chân. Cả dòng bấm được; cột số riêng bằng mono, có vạch dọc; dòng chính là vị trí ("Điều 4, Khoản 4"), dòng phụ là tên văn bản cắt một dòng; trạng thái và mũi tên `arrow-up-right` ở phải. Hover: nền `accent-muted`, mũi tên dịch 2px chéo. Nguồn đang mở trong viewer có nền `accent` và vạch 2px `foreground` bên trái, `aria-current="true"`.
- Được thêm trường `locator` và `doc_title` vào snapshot nguồn ở backend. Message cũ thiếu trường này thì lùi về `citation`.
- "Đoạn khác đã truy xuất" là dòng đóng mở có số lượng và chevron, mở ra cùng kiểu dòng nguồn. Bỏ tam giác mặc định của `<details>`.
- "Đã hiểu là: …" nằm ngay dưới câu hỏi, caption.
- **Đang chờ:** câu hỏi vào vị trí ngay; bên dưới là một dòng chữ có vệt sáng kiểu `ShimmeringText` ghi bước thật. Không spinner. `prefers-reduced-motion` thì chữ tĩnh.
- Câu trả lời xuất hiện bằng opacity và dịch lên 4px, 200ms, một lần. Mở lại hội thoại cũ thì không có hiệu ứng.
- **Từ chối:** icon `search-x`, tiêu đề 16/28 weight 500, lý do, rồi "Các đoạn gần nhất". Không màu đỏ.
- **Lỗi:** cùng khung, icon `circle-alert` màu `destructive`, nội dung, nút viền "Thử lại". Câu hỏi không được hiện hai lần: ảnh mobile hiện tại đang có hai khối "Câu này giả lập: lỗi". Tải lại trang sau lỗi thì câu hỏi chưa có trả lời vẫn phải kèm nút "Thử lại".
- Tự cuộn chỉ khi người dùng đang ở gần đáy; nếu không thì hiện nút "Xuống cuối". Câu trả lời mới dài thì đưa đầu câu hỏi vào tầm nhìn, đừng ném người dùng xuống cuối nguồn.

**Composer:** một khung duy nhất, bo 12px, viền `input`, nền `background`, `shadow-xs`. Ô chữ tự cao từ 1 đến 6 dòng rồi cuộn. Nút gửi vuông 32px, bo 8px, icon `arrow-up`, nằm **bên trong** góc phải dưới. Focus làm viền cả khung đậm lên, không vẽ outline quanh textarea bên trong. Dưới khung là caption "Enter để gửi, Shift+Enter để xuống dòng", ẩn trên mobile. Bản nháp giữ theo từng hội thoại. Khi đang chờ trả lời vẫn gõ được câu tiếp theo, chỉ khóa nút gửi.

**Trạng thái rỗng:** hiện có hai màn hình rỗng nối nhau và phải bấm "Bắt đầu trò chuyện" mới gõ được. Gộp thành một. Vào `/` là gõ được ngay; hội thoại chỉ được tạo khi gửi câu đầu, nên không còn danh sách đầy mục "Cuộc trò chuyện mới" trống.

- Tiêu đề 30/36 "Hỏi kho văn bản" giữa hai đường kẻ, một câu mô tả, rồi composer.
- Dưới composer: 3 câu mẫu xếp thành hàng kiểu SocialLinks01, có `arrow-up-left` để báo là điền vào ô nhập.
- Cuối cùng một hàng kiểu Metrics01 với số liệu thật từ `/api/status`: số văn bản và ngày tính hiệu lực.
- Phần trống còn lại trong khung phủ `dot-grid`. Chữ không nằm trên `dot-grid`.

## 5. Sidebar

- Hội thoại nhóm theo "Hôm nay", "7 ngày qua", "Trước đó". Mục đang mở: nền `accent`, weight 500.
- Nút xóa chỉ hiện khi hover hoặc focus vào dòng; trên cảm ứng nằm trong menu của dòng. Xóa xong hiện thông báo "Đã xóa cuộc trò chuyện" kèm "Hoàn tác" trong 6 giây; chỉ gọi API xóa khi hết giờ. Thêm đổi tên tại chỗ (API đã có).
- "Văn bản" nằm phía trên, cùng nhóm với "Cuộc trò chuyện mới", không bị đẩy xuống đáy. Kèm số lượng bằng mono.
- Chọn theme nhỏ gọn ở đáy, dạng viên thuốc 3 icon như `ThemeSwitcher` gốc, ô đang chọn trượt. Không kéo dài hết chiều ngang.
- Các dòng thẳng một mép trái. Hiện nút dùng 12px, danh sách dùng 8px, header dùng 16px.
- Mobile: ngăn trượt có hiệu ứng vào ra, khóa focus, Esc để đóng.

## 6. Trình xem văn bản

Hiện là một khối `<pre>` đặc chữ. Phải đọc được như một văn bản được dàn trang.

- **Header 60px:** số hiệu bằng mono, nút mục lục, mở toàn trang, đóng. Cuộn qua tiêu đề thì header hiện thêm tên văn bản, cắt một dòng.
- **Đầu văn bản:** tên 18/28; dưới là lưới 2×2 có đường kẻ: Ban hành, Hiệu lực từ, Trạng thái, Tính đến ngày. Thiếu dữ liệu ghi "—".
- **Quan hệ:** gộp các mục trùng cùng loại, cùng chiều, cùng văn bản. Hiện "được sửa đổi bởi QĐ 2017/QĐ-ĐHH" lặp 4 dòng giống hệt nhau; phải thành một dòng kèm "4 điểm". Quá 4 dòng thì thu gọn. Viết hoa chữ đầu nhãn.
- **Mục lục:** bỏ bức tường 22 nút. Thay bằng popover từ nút mục lục, mỗi dòng gồm "Điều 4" và tên điều. Trên desktop thêm dải vạch kiểu `TocMinimap` ở mép phải, vạch của điều đang đọc đậm và dài hơn.
- **Nội dung:** tách `raw` thành từng dòng, **giữ nguyên offset**, rồi định dạng theo loại:
  - Tiêu đề `Điều N.`: 16/24 weight 500, cách trên 32px.
  - Khoản `N.`: số thứ tự treo ở lề trái 24px, chữ thẳng cột.
  - Gạch đầu dòng và điểm `a)`: thụt thêm một cấp.
  - Phần quốc hiệu, tên cơ quan: caption, muted.
  - Khoảng cách đoạn 8px; bề rộng dòng tối đa 68 ký tự.
  - Không sửa, không bớt chữ nào. Viết test so nội dung đã dựng với `raw`, bỏ khoảng trắng.
- **Đoạn được trích dẫn:** hiện là vệt xám lem theo từng dòng với một cục đen ở đầu. Thay bằng nền khối liền `accent`, chạy hết bề rộng cột, vạch 2px `foreground` sát trái suốt chiều cao, bo 8px bên phải. Đoạn dài qua nhiều dòng vẫn là một khối. Khi vừa mở, nền đậm hơn rồi dịu về trong 600ms, một lần.
- **Đoạn đã bị sửa đổi:** thông báo nằm **ngay dưới đoạn được tô**, gồm trạng thái và nút "Xem đoạn thay thế". Hiện nằm tận đầu văn bản nên mở trích dẫn sẽ không thấy.
- Đang tải thì dùng khung xương đúng hình dạng, không phải chữ "Đang tải văn bản".
- Tay kéo: vùng bắt 8px, hover hiện vạch `foreground`, dùng được bằng phím mũi tên, nhớ độ rộng.

## 7. Trang văn bản

- Tiêu đề kiểu Blog02 giữa hai đường kẻ, kèm số kết quả bằng mono, mô tả ở hàng dưới. Khung rộng hơn chat: tối đa 64rem.
- Thanh công cụ dính dưới header: ô tìm có icon `search` và nút xóa; trạng thái là nhóm nút phân đoạn thay cho `<select>` mặc định của trình duyệt. Bộ lọc nguồn chỉ hiện khi có văn bản tải lên.
- Mỗi dòng trên desktop là lưới thẳng cột: số hiệu mono 176px, trích yếu tối đa 2 dòng, ngày, trạng thái. Đường kẻ giữa các dòng, hover cả dòng, đệm ngang 16px (hiện là 0 nên nền hover dính sát chữ). Mobile xếp chồng.
- Nhóm theo năm ban hành, tiêu đề năm dính khi cuộn.
- Từ khóa và bộ lọc nằm trên URL, giữ nguyên khi mở văn bản rồi quay lại; giữ cả vị trí cuộn.
- Có trạng thái đang tải, không có kết quả ("Không có văn bản khớp với …" kèm "Xóa bộ lọc") và lỗi kèm "Thử lại". Hiện cả ba đều thiếu hoặc sơ sài.
- Mở văn bản từ đây thì hiện trình xem cạnh danh sách, không nhảy sang màn hình chat.

## 8. Trạng thái hiệu lực

Một component `StatusMark` dùng chung: icon 14px kèm chữ 12px. Trường hợp cần chú ý mới nổi lên:

| Trạng thái | Icon | Màu icon | Màu chữ |
|---|---|---|---|
| Còn hiệu lực | `circle-check` | `success` | `muted-foreground` |
| Đã sửa đổi | `pencil-line` | `foreground` | `foreground` |
| Đã bị bãi bỏ hoặc thay thế, hết hiệu lực | `ban` | `destructive` | `destructive` |
| Chưa có hiệu lực | `clock` | `info` | `foreground` |

## 9. Chi tiết tay nghề

- Mọi control có đủ rest, hover, active, focus-visible, disabled. Bấm nút lùi về `scale(0.98)`. Hiện hầu hết nút không có hover.
- Chỉ chuyển động opacity, transform và màu; 120–200ms; không `transition-all`.
- Nút icon 32px, vùng chạm 44px trên mobile, có tooltip và `aria-label`.
- Bo góc: control 8px, khung 12px, phần tử bên trong bằng bo ngoài trừ đệm.
- `tabular-nums` cho số và ngày. `text-wrap: pretty` cho đoạn văn, `balance` cho tiêu đề.
- z-index đặt thành token có tên, không ghi số rải rác. Cỡ chữ đặt thành token, không `text-[30px]`.
- Dark mode: kiểm tra riêng đường kẻ, nền hover và khối tô sáng; tất cả phải nhìn thấy được.
- Mép cuộn dùng `ScrollFadeEffect` cho danh sách hội thoại và mục lục.

## 10. Cấu trúc code

`App.tsx` đang 896 dòng. Tách thành `src/components/` (Button, IconButton, StatusMark, SourceRow, Composer, Toast, Popover, SegmentedControl, ThemeSwitcher), `src/screens/` (Chat, Documents, Viewer), `src/layout/`, và `src/lib/` (hàm dựng văn bản có test). Không để file nào quá 300 dòng.

Không đổi hợp đồng API ngoài các trường thêm ở mục 4.

## 11. Cách làm và nghiệm thu

Làm theo thứ tự: khung và đường kẻ, chat, viewer, trang văn bản, sidebar, mobile. **Sau mỗi phần**, chụp ảnh ở 1440×900, đặt cạnh ảnh tham chiếu Lined và tự liệt kê 3 điểm còn kém nhất rồi sửa. Lặp ít nhất hai vòng mỗi màn hình. Đừng dừng ở "đã chạy được".

Orch sẽ mở app và kiểm tra:

- [ ] Đường kẻ nhìn thấy ở cả sáng và tối trên mọi màn hình; ba header thẳng một đường.
- [ ] Nheo mắt nhìn ảnh chat: câu hỏi, câu trả lời, nguồn là ba tầng tách bạch.
- [ ] Vào `/`, gõ và gửi ngay, không qua màn hình trung gian.
- [ ] Bấm nguồn: đoạn được tô thành khối liền, thông báo sửa đổi nằm cạnh, nguồn đang mở được đánh dấu.
- [ ] Không có quan hệ trùng, không có bức tường nút Điều.
- [ ] Không còn `<select>` và tam giác `<details>` mặc định.
- [ ] "Dữ liệu giả lập" xuất hiện đúng một lần.
- [ ] Dùng được hoàn toàn bằng bàn phím; focus luôn thấy rõ.
- [ ] 375px: không cuộn ngang; composer và viewer dùng thoải mái.
- [ ] Các test, ruff, typecheck, build ở mục 8 tài liệu 17 đều đạt; có test cho hàm dựng văn bản.

Báo cáo gồm ảnh sau khi sửa, tên cặp với `before-*`, lưu vào `outputs/app/ui-check/`: chat, chat kèm viewer, từ chối, lỗi, đang chờ, rỗng, danh sách văn bản; mỗi cảnh có sáng, tối và mobile. Nêu thẳng những điểm bạn còn thấy chưa đẹp.
