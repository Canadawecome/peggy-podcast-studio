# Peggy Podcast Studio

Dán link một tập Spotify có video, bấm **Dựng video** và nhận các MP4 dọc theo nhóm điểm. Peggy tự tìm đoạn, dựng Cold Open, căn phụ đề, xuất từng clip rồi xếp vào thư mục tương ứng. Không cần CSV, mã kênh hay duyệt bảng điểm để bắt đầu.

**[Tải ZIP](https://github.com/Canadawecome/peggy-podcast-studio/archive/refs/heads/main.zip)** · [Dựng nhiều video tùy chọn](#dựng-nhiều-video-tùy-chọn) · [Chất lượng nguồn](#đối-chiếu-kho-nguồn-và-kiểm-tra-độ-phân-giải)

## Bắt đầu trên Windows

1. Cài Python 3.12 có Tk và FFmpeg kèm FFprobe trong PATH. Giải nén ZIP, mở `Mo Peggy Doc.cmd`. Lần đầu cần Internet để cài các thư viện còn thiếu và tải mô hình nhận diện mặt.
2. Ở **Tự chọn đoạn**, dán link một tập Spotify công khai có hình và phụ đề, hoặc chọn MP4 có SRT cùng tên. Cũng có thể nhập kênh Spotify để lấy một tập phù hợp. Giữ nguyên thiết lập mặc định và bấm **Dựng video**.
3. Chọn **Mở kết quả**. Mỗi clip tự động dài **61–89 giây sau dựng**, 4K dọc (2160 × 3840), 30 fps, H.264 và AAC. Bản nguồn và SRT gốc được giữ nguyên. Phần chọn nội dung được tối ưu cho hội thoại tiếng Anh.

Ví dụ thư mục của một tập, tên video và điểm dưới đây dùng để minh họa

```text
90-100/
    94 - Why we fear change.mp4
80-89/
    85 - The advice I wish I had heard.mp4
70-79/
    76 - A different way to set boundaries.mp4
Kiem tra.html
Kiem tra.csv
```

## Chọn theo chất lượng từng tập

- Peggy đánh giá các đoạn khác nhau sau khi chuyển câu mở, lọc từ và căn nhịp. Chương trình dựng từ điểm cao xuống thấp. **Không đặt số clip cố định**. Một tập có thể ra 15, 20, nhiều hơn hoặc không có clip nào nếu thiếu đoạn đạt điều kiện. Mặc định bỏ qua đoạn dưới **70/100** và các đoạn cần giữ lại để kiểm tra.
- Điểm gồm câu mở **30**, mạch kể **25**, sức hút **25** và câu chốt **20**. Chương trình trừ điểm khi lặp ý, đổi chủ đề, quá nhiều lời phải lọc hoặc phụ đề quá nhanh. Điểm là đánh giá biên tập dựa trên các quy tắc trong [ranking.py](ranking.py). Không đo xu hướng trực tiếp hay xác suất viral.
- Thay đổi **Điểm sàn** nếu cần. Mốc 90 thuộc nhóm 90–100, 80 thuộc 80–89 và 70 thuộc 70–79. Hạ sàn xuống dưới 70 sẽ mở thêm nhóm 0–69. Thư mục chỉ được tạo cho nhóm có đoạn được chọn. Tên MP4 chứa điểm của chính clip đó. Điểm không in lên hình.
- Báo cáo `Kiem tra.html` tự ghi trong lúc chạy, có chi tiết điểm, mốc lọc âm và cảnh báo. Các đoạn dưới ngưỡng chỉ có thông tin đánh giá. Có thể chọn **Chỉ dựng thử 1 clip** để lấy một bản mẫu mà không ghi vào lịch xuất.
- [Vizard](https://help.vizard.ai/en/articles/8767566-how-many-clips-can-ai-generate) giải thích cách số clip thay đổi theo nguồn. [OpusClip](https://www.opus.pro/tools/ai-video-editor) mô tả cách xếp hạng từng đoạn. Peggy dùng thang điểm riêng và chạy trên máy.

### Cách dựng V2

Chế độ **Tự chọn đoạn** dùng V2 theo mặc định. Các quy tắc biên tập được thiết kế từ việc so sánh 16 TikTok và 4 YouTube Shorts. Chương trình chạy tại máy và không dùng credit vidIQ mỗi lần dựng.

- Khi chọn đoạn mới, Peggy cộng điểm cho chi tiết chuyển ý và câu kết liên quan tới câu mở. Điểm này hỗ trợ biên tập, không dự báo lượt xem.
- **Cold Open bắt buộc** trong Studio V2. Peggy chuyển một hoặc hai câu ở phía sau lên đầu, bỏ đoạn đó khỏi vị trí cũ và căn lại phụ đề, hình, tiếng cùng mốc bíp. Phần mở dài 2–10 giây sau khi rút khoảng lặng. Nếu thiếu điểm ngắt an toàn, chế độ tự chọn thử đoạn khác cùng tập. Với mốc hoặc tiêu đề đã duyệt, chương trình báo lỗi để giữ đúng nội dung bạn chọn.
- Mốc thử cho câu mở là 2–4 giây với tranh luận hoặc phát ngôn bất ngờ, 2–5 giây với hài, 3–6 giây với kiến thức, 4–7 giây với cảm xúc và 4–8 giây với tự sự. Peggy ưu tiên câu trọn ý. Khi đọc lại, chú ý điểm nối và xem lời đáp còn đúng ngữ cảnh không.
- Tiêu đề tự động hiện 3–5 giây. **Peggy nguyên bản** là kiểu phụ đề mặc định, với cụm tối đa 6 từ, màu và chuyển động theo lời thoại, có thể ghép hai dòng. Nếu máy có phông riêng, đặt tại `fonts/Bestoom Bold.otf`. Khi thiếu phông này, Peggy dùng Montserrat ExtraBold. Bộ dựng kiểm tra chuyển động để tránh nhầm ảnh chân dung trong nền với khách mời.
- Dùng `--peggy-version 1` để thử lại kiểu dựng cũ. `--headline-seconds` vẫn ưu tiên thời gian nhập tay. Chế độ **Cắt theo mốc** dùng mốc do bạn chọn.

### Dựng từ dòng lệnh

```powershell
git clone https://github.com/Canadawecome/peggy-podcast-studio.git
cd peggy-podcast-studio
python -m pip install -r requirements.txt -r requirements-studio.txt
python shorts.py "LINK_TAP_SPOTIFY"
python shorts.py episode.mp4 --min-score 80 --output renders
python studio.py episode.mp4 --portrait --start 90 --duration 65 -o portrait.mp4
```

### Xuất biến thể media tùy chọn

Nguồn luôn được giữ nguyên. `tools/export_variant.py` tạo một bản giao mới
với metadata container đã xóa, GOP cố định và âm thanh AAC. H.265 dùng
`hevc_nvenc` khi máy có NVENC, hoặc có thể chọn `libx265` để chạy bằng CPU.
Các thay đổi hình và tiếng đều bị giới hạn để tránh làm giảm trải nghiệm xem.

```powershell
# H.265 NVENC, 29.97 fps, GOP 60, crop 3% mỗi cạnh, fade đầu/cuối
python tools/export_variant.py input.mp4 -o output.mp4 --fps 30000/1001 `
  --crop 0.03 --fade 0.20

# Máy không có NVENC
python tools/export_variant.py input.mp4 -o output.mp4 --codec libx265
```

Các tùy chọn gồm `--speed 0.97..1.03`, `--eq`, `--unsharp`, `--grain`,
`--audio-pitch 0.95..1.05`, `--audio-eq` và `--ambience file.wav
--ambience-db -18`. `--mirror` nên chỉ dùng khi hình không có chữ hoặc logo
cần đọc. Không dùng nhiều hiệu ứng cùng lúc. Hãy xem lại bản xuất và quyền
sử dụng nội dung trước khi đăng.

| Chế độ | Hành vi |
| --- | --- |
| `shorts.py` | Chọn đoạn 61–89 giây, tránh đoạn trùng theo thời gian và lời, chuyển câu mở lên đầu, điều chỉnh nhịp, kiểm tra câu kết, thêm headline và chữ Peggy. Ưu tiên hội thoại tiếng Anh. Mặc định xuất mọi đoạn đạt từ 70 điểm. |
| `--topic "friendship"` | Lọc theo từ khóa trong phụ đề. |
| `--sample` | Xuất một MP4 thử và bỏ qua ghi lịch. `--preview` chỉ xuất kế hoạch. |
| `--bleep beep` | Bíp và che một số từ tục tiếng Anh trong chế độ tự chọn. Dùng `mute` để tắt tiếng ở các mốc đó. Cần nghe lại trước khi đăng. |
| `--no-grade` | Dựng nhanh, giữ màu gốc và phụ đề động. |
| `--span` | Bật thêm SPAN 2×. Chi phí tính toán cao, nhất là trên CPU. |
| `--captions ass` | Dùng kiểu phụ đề karaoke cũ. |
| `--captions peggy-compact` | Chọn lại kiểu phụ đề một dòng, tối đa 4 từ và tô vàng từ đang nói. |
| `studio.py --portrait` | Dựng theo mốc, giữ lời và tiếng gốc. Chọn `--framing auto`, `center` hoặc `fit`. Mặc định 4K dọc. Dùng `--size 1080p` để giảm độ phân giải. |

Chế độ tự chọn cần phụ đề gốc. Nếu đã có Whisper trên máy, Studio dùng thêm nhận dạng giọng để căn từ. Khi chưa có mô hình, các mốc có thể chỉ là ước lượng. Cắt theo mốc có thể chép lời nếu thiếu SRT. Nguồn SDR nên dùng pixel vuông và xoay đúng chiều trước khi đưa vào.

Chế độ tự chọn bám khuôn mặt theo cảnh, xếp trên dưới khi có hai người, giữ toàn cảnh trên nền mờ khi thiếu điểm bám. Hãy kiểm tra lại cảnh quay nghiêng và lúc nhiều người cùng nói. Thang điểm chỉ hỗ trợ chọn đoạn.

Dùng `--count` khi chủ động muốn giới hạn số clip tối đa cho một lần chạy dòng lệnh. Mặc định không có giới hạn số lượng. Các mốc trong `*.peggy.json` của video tự chọn tính từ **đầu clip đã dựng**. Dùng tệp kế hoạch của chế độ theo mốc nếu cần dựng lại theo thời gian nguồn. Bản GitHub không chứa tài liệu riêng của từng nhóm, kho clip hoặc lịch đăng. Dữ liệu theo dõi trùng lưu cục bộ.

Bộ dựng kết hợp [Peggy Studio](https://github.com/Canadawecome/peggy-studio/tree/456d92bf5ff173879321e1685638545b64a8cc69) với công cụ chọn đoạn podcast. Một số hàm chọn đoạn và tạo phụ đề được điều chỉnh từ OpenShorts theo giấy phép MIT trong [core/LICENSE](core/LICENSE). Phông Montserrat đi kèm theo [SIL OFL](core/fonts/Montserrat-OFL.txt).

## Dựng nhiều video tùy chọn

1. Chọn **Nhiều kênh** khi cần xử lý danh sách. Sao chép [mẫu CSV](examples/channels.csv), thêm hoặc xóa dòng tùy ý. Mỗi dòng có một link tập Spotify hoặc đường dẫn MP4 trong cột `source`. Đường dẫn tương đối tính từ thư mục chứa CSV. Bỏ qua dòng trống.
2. Chỉ `source` là bắt buộc. Cột `channel` là tên thư mục tự đặt, bỏ trống để dùng `Video-01`, `Video-02`… Mỗi tên và tập chỉ xuất hiện một lần. Cột `topic` lọc theo từ khóa. `min_score` điều chỉnh điểm sàn từng dòng. Để trống để dùng mặc định 70. CSV cũ có cột `count` vẫn đọc được và chương trình bỏ qua cột đó.
3. Bấm **Dựng video**. Tăng số tác vụ song song từ 1 lên tối đa 4 nếu máy đủ tài nguyên. Trong `Peggy Score - <tên CSV>`, mỗi nguồn có thư mục riêng với các nhóm điểm bên trong. `progress.html` và `progress.xlsx` thống kê từng nhóm, điểm và đường dẫn MP4.

```powershell
python batch.py kenh.csv --output batch-output --workers 1
```

- `--check` kiểm tra hàng đợi, chưa kiểm tra nội dung hình tiếng. `--preview` có thể tải nguồn và tạo kế hoạch kèm SRT trong `.peggy-batch/preview`, chưa xuất MP4 dọc. Bản dựng dùng lại nguồn đã lưu. Hãy dành đủ dung lượng cho video gốc và clip.
- Khi dựng hàng loạt, Peggy lấy 11 khung hình mẫu mỗi ứng viên. Mặc định cần ít nhất 10 khung đọc được, 6 khung có mặt người và 5 lần có chuyển động. Cách lọc này có thể bỏ sót cảnh ít chuyển động hoặc nhận nhầm hình có người. Dùng `--allow-stills` để bỏ bước sàng lọc. Khi chạy `shorts.py` riêng, bật bằng `--check-speakers`.
- Mỗi clip xuất qua bộ kiểm tra hình, âm thanh và đồng bộ. Trước khi giao vào thư mục kênh, công cụ kiểm tra độ dài 61–89 giây, phụ đề Peggy nguyên bản và Cold Open 2–10 giây đã được chuyển khỏi vị trí cũ. Tập không có đoạn đạt vẫn được ghi nhận là hoàn tất.
- Để tiếp tục, giữ nguyên tệp CSV và thư mục lưu, đóng Excel rồi chạy lại. Công cụ đọc `segments.json`, bỏ qua các nguồn đã hoàn tất và giữ lại các đoạn đã xuất. Xem `.peggy-batch/renders/<mã kênh>/render.log` và các báo cáo kiểm tra trong từng lượt. Dùng thư mục trống khi đổi lô, đổi ngưỡng hoặc cập nhật từ bản cũ.
- Giữ thư mục `.peggy-batch` để tiếp tục công việc. Hệ thống dùng liên kết cứng cho MP4 nếu ổ đĩa hỗ trợ. Hãy sao chép sang nơi khác trước khi chỉnh sửa nội dung tệp. Lịch chống trùng theo mốc và lời thoại được lưu trong `studio-history.sqlite` trên máy.

## Đối chiếu kho nguồn và kiểm tra độ phân giải

```powershell
python scan.py --registry kho-nguon.csv
python scan.py --show "LINK_KENH_SPOTIFY" --registry "LINK_TAB_TONG_GOOGLE_SHEETS"
python batch.py kenh.csv --check --registry kho-nguon.csv
python download.py "LINK_TAP_SPOTIFY" --list-quality
python tools/check_4k.py
```

- Kho chung có thể là CSV hoặc một tab Google Sheets cho phép đọc CSV qua link. Đưa **link hoặc URI Spotify dạng văn bản** vào các ô. Dùng link có `gid` của tab tổng để quét cả nhóm. Nếu cần đăng nhập, hãy xuất tab ra CSV cục bộ. Chương trình chỉ đọc, không sửa Sheets. Thiếu link Spotify hợp lệ sẽ khiến lượt kiểm tra dừng lại.
- Đặt biến môi trường `PEGGY_REGISTRY` để `scan.py` tự kiểm tra mỗi lần tìm nguồn. Công cụ bỏ qua mã kênh và tập đã có trước khi tìm mới, giữ lịch sử tìm kiếm. Với `batch.py`, chỉ truyền `--registry` khi muốn loại cả nguồn đã đăng ký trong kho. Đối chiếu kho dựa trên ID Spotify, không nhận diện nội dung đăng lại dưới ID khác hay MP4 đã đổi tên. Phần dựng có thêm lịch đối chiếu lời thoại trên máy.
- `--list-quality` chỉ đọc thông tin nguồn công khai. Dấu `*` đánh dấu luồng H.264 được chọn theo chiều cao rồi bitrate. Trình tải ghép nguyên luồng H.264 và AAC có sẵn. Nguồn H.264 2160p có thể được lưu ở 2160p khi Spotify cung cấp. Lệnh `tools/check_4k.py` dùng dữ liệu mô phỏng để kiểm tra ngoại tuyến. `studio.py --size 4k` điều khiển độ phân giải đầu ra.
- Bản công khai kèm mã nguồn, bộ kiểm thử, phông Montserrat và biểu mẫu trống. Thư viện clip cũ, lịch đăng, từ lọc tùy chỉnh, số liệu TikTok và danh sách kênh của từng nhóm do người dùng quản lý trên máy. Chế độ **Kho có sẵn** chỉ xuất hiện khi đã có bộ dữ liệu thư viện tương ứng. Dùng chế độ **Tự chọn đoạn** hoặc **Nhiều kênh** trên bản cài mới.

## Peggy Studio

Dựng video dọc hoặc ngang từ tệp SDR có sẵn. Studio phục hồi chi tiết bằng SPAN 2×,
theo dõi vùng mắt bằng YuNet, chỉnh màu và đẩy máy nhẹ theo câu nhấn. Phụ đề
Peggy được vẽ theo từng từ sau bước đổi kích thước, có bóng, ánh màu và viền sáng.

Dự án tách từ [spotify-podcast-video](https://github.com/Canadawecome/spotify-podcast-video/tree/3139673b1e17a3520eb463e883d99f6e5557e176).
Các lệnh tải và quét cũ vẫn hoạt động độc lập. Dùng `studio.py` cho bước dựng mới.

## Dựng thử trên Windows

Cài Python 3.12 và FFmpeg trong PATH. Chạy trong PowerShell với tệp video sạch
chưa có chữ. Mỗi lần xuất cần một tên MP4 mới.

```powershell
git clone https://github.com/Canadawecome/peggy-podcast-studio.git
cd peggy-podcast-studio
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-studio.txt
.\.venv\Scripts\python.exe studio.py clip.mp4 --size 1080p --duration 8 --no-ai -o preview.mp4
```

Lệnh trên thử nhanh màu, chuyển động và chữ. Nếu có `clip.srt`, Studio dùng nội dung
đó. Nếu thiếu, faster-whisper tự chép lời. Lần đầu có thể cần tải mô hình giọng nói.
Thêm `--timing srt` để ước lượng nhịp từ SRT và bỏ qua nhận giọng.

### Xuất 4K

Video dựng mới mặc định có cạnh dài 3840 px. Peggy Dọc, Shorts, Classic, Batch và chế độ thêm headline xuất 2160 × 3840. Studio và `style_subs.py` giữ tỷ lệ khung hình gốc khi không chuyển sang khung dọc. Nguồn độ phân giải thấp được phóng lớn. Bản tải gốc giữ nguyên chất lượng nguồn.

```powershell
.\.venv\Scripts\python.exe studio.py clip.mp4 --size 4k --srt clip.srt -o final.mp4
```

Nếu chưa có SRT, bỏ `--srt clip.srt`. Studio lưu `final.mp4` cùng `final.json`.
Tệp JSON chứa lời thoại, mốc từng từ, hiệu ứng, màu và thông tin lần dựng.
Chỉnh `cues` trong bản sao rồi dùng `--plan` để dựng lại trên cùng video.
Các mốc trong JSON tính từ đầu nguồn. JSON của bản xem thử chỉ có lời của đoạn đã chọn.

| Tùy chọn | Khi nào dùng |
|---|---|
| `--size 4k` | Mặc định cạnh dài 3840 px. Khung 9∶16 ra 2160 × 3840, khung 16∶9 ra 3840 × 2160. |
| `--size 1080p` hoặc `--size source` | Xuất cạnh dài 1920 px hoặc giữ kích thước nguồn. |
| `--start 10 --duration 5` | Xem thử 5 giây bắt đầu tại giây 10. |
| `--no-subs` | Chỉ xử lý hình và giữ tiếng. Không có nhịp chữ để kích hoạt zoom. |
| `--no-ai` | Bỏ SPAN và YuNet. Phần chép lời vẫn chạy nếu cần. |
| `--max-zoom 1` | Giữ nguyên bố cục. Mặc định zoom tối đa 1,09× theo các hiệu ứng chữ. |
| `--font "fonts/Bestoom Bold.otf"` | Dùng phông cục bộ mà bạn có quyền sử dụng. |
| `--tile 256` | Giảm kích thước mỗi vùng SPAN khi thiếu bộ nhớ. |
| `--plan final.json` | Dùng lại phụ đề đã kiểm tra thay cho nhận giọng. |
| `--pip-overlay overlay.png --pip-opacity 0.02` | Thêm một lớp PiP nhẹ ở góc phải dưới. |
| `--light-sweep 0.04` | Quét sáng chuyển động với độ đậm thấp. |
| `--brightness-amp 0.02 --brightness-period 8` | Dao động brightness nhẹ theo chu kỳ. |
| `--subtitle-blur 0,0.78,1,0.12` | Làm mờ vùng phụ đề cứng trước khi vẽ phụ đề mới. |

Các hiệu ứng này chạy trong Studio trước bước vẽ phụ đề. PiP nhận ảnh PNG/JPG
và giữ alpha nếu ảnh có kênh trong suốt. Độ đậm PiP được giới hạn ở 3% để
giữ hình tự nhiên. Vùng blur dùng tọa độ chuẩn hóa `x,y,w,h` từ 0 đến 1.

### Tăng tốc SPAN trên Windows

CPU có thể mất nhiều giây mỗi khung 4K. Dùng môi trường DirectML riêng
để tránh cài hai gói ONNX Runtime trùng nhau. Ví dụ dưới dùng SRT có sẵn.

```powershell
python -m venv .venv-dml
.\.venv-dml\Scripts\python.exe -m pip install -r requirements-studio-dml.txt
.\.venv-dml\Scripts\python.exe studio.py clip.mp4 --provider dml --timing srt --srt clip.srt --duration 5 -o gpu-test.mp4
```

Môi trường DirectML nhận cả `--plan final.json` thay cho `--timing srt --srt clip.srt`.
Khi cần chép lời tự động cho cả video, chạy bản đầu bằng môi trường chính
với `--no-ai --size source` rồi chuyển JSON sang lần dựng GPU. Chạy trên video gốc
để tránh chồng phụ đề. Mã hóa hình dùng libx264. Bản đầy đủ sao chép âm thanh tương
thích MP4, bản cắt ngắn mã hóa lại thành AAC.

### Mô hình và giới hạn

Studio chỉ tải trọng số khi cần, kiểm SHA-256 và lưu ở `~/.cache/peggy-studio`.
Chạy `python studio_models.py` trong môi trường đã cài để tải trước hai mô hình hình ảnh.

- [2xLiveActionV1 SPAN của jcj83429](https://github.com/jcj83429/upscaling/tree/main/2xLiveActionV1_SPAN) phục hồi độ sáng chi tiết. Màu lấy từ nguồn.
- [YuNet của OpenCV Zoo](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) xác định vùng mắt. Khi phát hiện nhiều mặt hoặc đường chia màn hình, Studio hạn chế zoom.

Video giữ tỉ lệ nguồn, nhịp hình và thứ tự cảnh. Hãy xử lý xoay và chuyển HDR
sang SDR trước khi chạy. Nguồn có cạnh dài trên 1920 px dùng chi tiết sẵn có,
bỏ qua SPAN. Chi tiết do AI ước lượng có thể thay đổi khi tóc, râu hoặc mắt chuyển
động. Lệnh này tự chọn nhịp từ phụ đề, không chứa mốc dựng tay hay video mẫu riêng.

Kiểm thử bằng `python -m unittest discover -s tests -v` trong môi trường chính.

## Spotify downloader

Save a public Spotify video podcast as an MP4 with Python and FFmpeg.
The script selects the highest-resolution H.264 video and highest-bitrate
AAC audio available, then merges them without re-encoding.

## Quick start

Install Python 3.10+ and FFmpeg. Check that `ffmpeg -version` works in your terminal.

```sh
git clone https://github.com/Canadawecome/peggy-podcast-studio.git
cd peggy-podcast-studio
python -m pip install -r requirements.txt
python download.py "https://open.spotify.com/episode/5oZgmAwoPSSsKyChhE6lGP" -o episode.mp4
```

Replace the URL with your episode link. Omit `-o` to save as `<episode-id>.mp4`
in the current directory. Existing files are preserved. Use `-j 4` to reduce
concurrent requests from the default of 8. Allow about twice the final file
size in free space during remuxing.

## Hướng dẫn nhanh

Cài Python 3.10 trở lên và FFmpeg, sau đó chạy các lệnh ở trên.
Thay đường dẫn mẫu bằng link tập podcast bạn muốn tải. Dùng
`-o "ten video.mp4"` để đặt tên tệp. Nếu tên đã tồn tại, hãy chọn tên khác.

Công cụ chỉ tải video công khai, không mã hóa. Không cần đăng nhập hay cookie.
Nếu Spotify chỉ cung cấp bản xem trước, yêu cầu đăng nhập hoặc giới hạn khu vực,
công cụ có thể dừng mà không tạo tệp.

## Scope

This unofficial tool uses the public Spotify embed player. Its data format
can change. Only single-part, unencrypted video episodes with compatible
streams are supported. No login, cookies, DRM removal or region switching.
Use only for content you have permission to download.

## Subtitles / Phụ đề

By default, the downloader also saves available Spotify captions as UTF-8 SRT.
A single track uses the video basename, e.g. `episode.srt`. Multiple tracks
use language suffixes such as `episode.en-us.srt`. Existing files are kept.
A missing subtitle track does not prevent the video download.

```sh
python download.py "https://open.spotify.com/episode/5oZgmAwoPSSsKyChhE6lGP" -o episode.mp4 --subs-only
```

Mặc định, script tải cả video và phụ đề có sẵn trên Spotify. Để chỉ tải
phụ đề, dùng `--subs-only` và truyền đường dẫn video vào `-o` như ví dụ trên.
Dùng `--no-subs` để chỉ tải video. Công cụ giữ ngôn ngữ gốc, không tự dịch.
Nếu không có phụ đề, chế độ `--subs-only` trả về mã lỗi 1.

## Peggy · chia cụm và căn từng từ tự động

Dùng `--sub-style peggy` để chia lời thoại thành cụm ngắn, hiện từng từ theo
tiếng nói và tự chọn màu, hiệu ứng, một dòng hoặc hai dòng. Công cụ chạy cục bộ
trên CPU. Cần Python 3.10 trở lên, FFmpeg và các thư viện tùy chọn sau.

```sh
python -m pip install -r requirements.txt -r requirements-peggy.txt
python style_subs.py episode.mp4 --sub-style peggy --duration 20 -o preview.mp4
```

Thay `episode.mp4` bằng video sạch. Nếu đã có chữ gắn vào hình, hãy dùng bản
trước khi thêm chữ. Lần nhận giọng đầu tiên có thể tải mô hình Whisper Base
từ Hugging Face. Video và tiếng nói được xử lý trên máy. Không cần khóa API.

**Tải kèm phụ đề động hoặc xử lý video có sẵn**

```sh
python download.py "https://open.spotify.com/episode/5oZgmAwoPSSsKyChhE6lGP" -o episode.mp4 --sub-style peggy
python scan.py --download 5oZgmAwoPSSsKyChhE6lGP --sub-style peggy
python style_subs.py episode.mp4 --srt episode.en-us.srt --sub-style peggy --speech-lang en --sub-model small -o take2.mp4
```

- Lệnh tải giữ MP4 và SRT gốc. Lệnh hàng loạt dùng mã tập có trong
  `episodes.json`. Khi không có bản Spotify và bạn không bắt buộc
  `--sub-lang`, Peggy có thể tự chép lời từ âm thanh.
- Lệnh cục bộ tìm tệp `episode.srt` cạnh `episode.mp4`. Dùng `--srt` để chọn
  tệp khác. Bỏ `--duration` để dựng đến hết tập. Khi cắt thử bằng `--start`
  và `--duration`, SRT vẫn tính theo giây trên video gốc.
- `--sub-lang` chọn ngôn ngữ **bản SRT của Spotify**. `--speech-lang` chỉ
  ngôn ngữ **người nói** như `en` hoặc `vi`. Mặc định Whisper tự nhận diện.
  Công cụ không dịch. Với SRT đã dịch, nên chọn `--sub-timing srt`.

| Chế độ căn nhịp | Cách chạy |
| --- | --- |
| `--sub-timing auto` (mặc định) | Dùng Whisper để lấy mốc từng từ. Giữ cách viết trong SRT khi có. Nếu không nhận giọng được, dùng mốc ước lượng từ SRT và báo kết quả. |
| `--sub-timing speech` | Yêu cầu nhận giọng thành công. Khi có SRT, phải khớp ít nhất một từ. Những từ chưa khớp vẫn được đánh dấu ước lượng. |
| `--sub-timing srt` | Chỉ dùng thời gian trong SRT, chia theo độ dài từ và dấu câu. Không tải mô hình. Chỉ cần `requirements-subs.txt` cho lệnh cục bộ. |

**Màu và chuyển động.** Bộ chia xét khoảng nghỉ, dấu câu, tốc độ nói và
độ dài dòng. Quy tắc Anh và Việt nhận biết một số câu hỏi, phủ định,
câu cảm thán, ý đối lập và cụm lặp lại. Ví dụ, hai vế đối lập có thể nằm
trên hai dòng khác màu. Có bốn hiệu ứng gồm chữ trượt nhẹ, quét sáng,
nhấn mạnh và viền sáng có tia. Từ khóa có thể gây nhầm khi nói mỉa hoặc
dùng tên riêng. Nên xem thử đoạn có nhiều người nói cùng lúc.

**Phông và vị trí.** Dùng `--sub-font "path/to/font.otf"` hoặc đặt bản
Bestoom Bold bạn có quyền sử dụng tại `fonts/Bestoom Bold.otf` cạnh script.
Kho không kèm phông. Nếu thiếu, chương trình dùng phông đậm trên hệ thống.
Mặc định tâm phụ đề ở 58% chiều cao khung, điều chỉnh bằng `--sub-y 0.62`.

**Đầu ra.** Với `episode.mp4`, bạn nhận `episode.peggy.mp4` và
`episode.peggy.json`. Khi dùng `-o take2.mp4`, tên tệp kèm là `take2.json`.
Tệp JSON chứa lời thoại, các mốc theo giây nguồn, màu, lý do chọn hiệu ứng,
vị trí và số từ theo từng loại mốc. `speech` là lời do Whisper nhận dạng,
`aligned` là từ trong SRT khớp với tiếng nói, `estimated` là mốc nội suy.
Mô hình có thể bỏ sót từ hoặc nghe nhầm tên. Công cụ kiểm tra lại một số
khoảng trống dài còn giọng nói. Giữ tệp JSON riêng nếu lời thoại nhạy cảm.

## Zyphx · phụ đề động

Để thử nhanh trên một video đã có sẵn, đặt `episode.mp4` và `episode.srt`
cùng thư mục với công cụ. Dùng Python 3.10 trở lên và FFmpeg trên PATH.
Cài thêm thư viện dựng chữ một lần, rồi xuất thử 10 giây.

```sh
python -m pip install -r requirements-subs.txt
python style_subs.py episode.mp4 --duration 10 --sub-style zyphx-gold -o preview.mp4
```

| `--sub-style` | Hiệu ứng | Tệp xuất mặc định |
| --- | --- | --- |
| `zyphx` | Lời thoại trắng đậm, hai lớp bóng và quầng sáng nhẹ | `episode.zyphx.mp4` |
| `zyphx-gold` | In hoa, từ cuối cụm chuyển từ trắng sang vàng kèm tia sáng | `episode.zyphx-gold.mp4` |
| `zyphx-title` | Chữ lớn ở gần giữa khung hình | `episode.zyphx-title.mp4` |

**Tải và dựng trong một lệnh** sau khi cài cả `requirements.txt` và
`requirements-subs.txt`. Thay đường dẫn hoặc mã tập bằng lựa chọn của bạn.

```sh
python download.py "https://open.spotify.com/episode/5oZgmAwoPSSsKyChhE6lGP" -o episode.mp4 --sub-style zyphx
python scan.py --download 5oZgmAwoPSSsKyChhE6lGP --sub-style zyphx-gold
```

Lệnh quét cần mã tập có trong `episodes.json`. Khi có nhiều ngôn ngữ, công
cụ ưu tiên `en`, rồi `en-US`, rồi đến bản SRT có nội dung tiếp theo trong
danh sách Spotify. Để chỉ dùng một ngôn ngữ, thêm `--sub-lang vi` hoặc mã
có sẵn của tập. Khi thiếu phụ đề, ba kiểu Zyphx báo lỗi và giữ video vừa tải.
Không kết hợp `--sub-style` với `--subs-only` hay `--no-subs`.

**Dựng lại từ SRT** bằng `style_subs.py` để đổi kiểu mà không tải lại phim.
Truyền `--srt` nếu tên phụ đề khác tên video. `--start` và `--duration`
tính bằng giây trên video gốc. Bỏ hai tùy chọn này để dựng trọn tập.

```sh
python style_subs.py episode.mp4 --srt episode.en-us.srt --start 60 --duration 12 --sub-style zyphx-gold --sub-y 0.72 -o sample.mp4
```

- `--sub-y` đặt tâm chữ tính từ mép trên theo tỉ lệ 0.05–0.95.
  `--sub-font "path/to/font.ttf"` chọn phông TTF hoặc OTF bạn có quyền dùng.
  Mặc định chương trình chọn phông đậm trên máy. Với Linux có thể cài DejaVu Sans.
- `zyphx_titles.py` tách riêng bộ dựng chữ của Zyphx Studio V4. Từng từ hiện
  dần tại vị trí đã tính sẵn. Khi SRT chỉ có mốc theo câu, chương trình ước
  lượng thời điểm của từng cụm ngắn theo độ dài và dấu câu. Để canh chính
  xác, hãy cung cấp một mốc SRT riêng cho từng cụm. Không tự dịch hoặc tạo
  lời thoại khi thiếu SRT.
- Bản có chữ là MP4 H.264 mới, cần thời gian mã hóa và dung lượng trống.
  Dùng video SDR có kích thước chẵn. Khi dựng trọn tập, âm thanh AAC được
  sao chép nguyên luồng. Bản xem thử cắt theo thời gian sẽ mã hóa lại âm thanh.
  Các tệp đầu vào được giữ nguyên. Không cần After Effects hay Topaz.
- Không truyền `--sub-style` vào lệnh tải thì cách lưu MP4 và SRT vẫn như cũ.
  Kiểm thử ngoại tuyến sau khi cài đủ thư viện bằng
  `python -m unittest discover -s tests -v`.

## Quét podcast và đối chiếu YouTube

Cài các thư viện bằng `python -m pip install -U -r requirements.txt`. Chạy
`python scan.py` để kiểm tra tối đa 10 tập gần đây mỗi kênh trong danh sách
5 kênh ở đầu file. Công cụ giữ video H.264 công khai từ 1080p, dài hơn
30 phút. Mỗi tập có hai truy vấn YouTube, mỗi truy vấn lấy tối đa 15 kết quả.

```sh
python scan.py --show https://open.spotify.com/show/5EqqB52m2bsr4k1Ii7sStc --limit 5
python scan.py --refresh
python scan.py --daily
python scan.py --download 5oZgmAwoPSSsKyChhE6lGP
```

- Lặp lại `--show` để quét thêm kênh. Số tập phụ thuộc vào trang Spotify công khai.
- `episodes.json` lưu theo mã tập để tránh trùng. `episodes.xlsx` được tạo lại sau mỗi lượt.
  Dùng `--output ten.json` để lưu danh sách riêng. Đừng sửa trực tiếp bản Excel nếu cần giữ ghi chú.
- `--daily` chạy lại sau mỗi 24 giờ khi chương trình đang mở. Nhấn Ctrl+C để dừng.
  Mặc định chỉ kiểm tra tập mới và thử lại những tập thiếu kết quả.
  Thêm `--refresh` để kiểm tra lại cả các tập đã lưu trong phạm vi quét.
- `--download` nhận một hoặc nhiều mã tập đã quét ở cuối link Spotify.
  Mỗi tập được lưu thành MP4 kèm phụ đề nếu có. Không tự tải trong khi quét.
- Kết quả nằm trên máy. Lệnh này không yêu cầu quyền truy cập Google Drive.

### Cách đọc kết quả

Công cụ đếm video duy nhất và so khớp từ trong tiêu đề cùng thời lượng.
“Có thể đủ tập” cần trùng ít nhất 70% từ khóa và thời lượng trong khoảng
89–112% bản Spotify. “Có thể là clip” dành cho video ngắn hơn 55% với
ít nhất 65% từ khóa trùng nhau. “Cần đối chiếu” là các kết quả gần giống.
“Thiếu kết quả” xuất hiện khi tìm kiếm lỗi hoặc có dưới 5 kết quả mà
không tìm thấy ứng viên. “Chưa thấy bản đủ” chỉ áp dụng trong mẫu đã tìm.
Kiểm tra link YouTube trước khi kết luận vì bản đăng lại có thể đổi tên
hoặc chỉ có âm thanh.
