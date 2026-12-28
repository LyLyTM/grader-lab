# grader-lab

Mô hình đồ chơi **exact** (`fractions.Fraction`, không float) về **chương
trình chấm đáp án (answer grader) trong các repo suy luận toán của LLM**:
cùng một tập đáp án, grader khác nhau cho tỉ lệ chấp nhận khác nhau tới
mức nào, lỗi nằm ở đâu (chấp nhận sai hay từ chối oan), và thứ hạng mô
hình có lật chỉ vì đổi grader hay không.

Lấy cảm hứng từ abstract của arXiv:2612.39009, *"Answer Graders in LLM
Math Reasoning Repositories"* (Ehsan Rassekh, nộp 23/12/2026): khảo sát
57 repo phổ biến, 25 repo có file grader, các bản sao hiếm khi được sửa
sau khi thêm vào, 12/25 repo chứa file gọi `eval()` — mẫu gắn với một lỗ
hổng đã công bố; grader thuộc các họ khác nhau bất đồng trên đầu vào đơn
giản; trên 220 phản hồi một đáp án số từ VerifierBench, tỉ lệ chấp nhận
dao động 6,8%–57,7% tuỳ grader, trong khi người gán nhãn chấp nhận
55,9%; khuyến nghị: bài báo nên ghi rõ grader đã dùng và code chấm sao
chép cần được bảo trì.

**Lab này không tái lập repo, grader hay số đo của bài báo** (chỉ đọc
abstract). Nó tự hình thức hoá các họ grader trên census dạng bề mặt đáp
án tự dựng, liệt kê toàn bộ, không ngẫu nhiên. Các con số đồ chơi không
so trực tiếp được với 6,8%–57,7%/55,9% của bài báo.

## Thiết lập đồ chơi

- 10 giá trị tham chiếu (1/2, 3/4, 2, 1/3, 7/8, 5/2, 0, 123/100, 1000,
  1/200) × các dạng bề mặt mô hình có thể xuất: phân số chưa rút gọn,
  thập phân, số 0 cuối, dấu +, `\boxed{}`, `$...$`, đơn vị, khoảng
  trắng, dấu chấm cuối, `1 / 2`, biểu thức `(1+0)/2`, `50%`, cùng các
  ca suýt đúng (+1/100, +1/10, đổi dấu, nghịch đảo phân số, điểm phần
  trăm không dấu %). Tổng 202 dòng, nhãn người: 137/202 = 67,8% đúng.
- 11 grader: `string_exact`, `string_normalised`, `numeric_exact`,
  `decorated_exact` (bỏ trang trí), `expression` (parser biểu thức an
  toàn qua AST, thay `eval()`), `percent_aware`, `full` (kết hợp cả ba),
  dung sai tuyệt đối/tương đối, làm tròn 2 chữ số thập phân.

## Phát hiện chính (kiểm chứng bằng test + benchmark)

1. **Cùng một census, tỉ lệ chấp nhận trải 9,9% → 67,8% chỉ vì đổi
   grader** (người: 67,8%): string_exact 9,9%, string_normalised 18,3%,
   numeric_exact 32,2%, decorated_exact 47,0%, percent_aware 50,5%,
   expression 64,4%, full 67,8%. Grader chuỗi "đo" định dạng xuất của mô
   hình nhiều hơn đo toán.
2. **Mọi grader exact đều có 0 chấp nhận sai; toàn bộ lỗi là từ chối
   oan** (string_exact từ chối oan 117/137 đáp án đúng). Ngược lại dung
   sai mua chấp nhận bằng chấp nhận sai: tol_abs 1/1000 → 1 false+,
   1/100 → 13, 1/10 → 23, trong khi từ chối oan **không đổi** (42) —
   dung sai không chữa được mù định dạng (boxed/đơn vị/%), nó chỉ nới
   biên số. Biên dung sai bao hàm: đáp án lệch đúng ε được chấp nhận,
   nên +1/100 lọt qua tol 1/100.
3. **Bất đồng cặp lớn nhất 117/202 = 57,9%** (string_exact vs full) —
   hai grader "hợp lý" có thể bất đồng trên hơn nửa số đáp án đơn giản.
4. **Thứ hạng mô hình lật chỉ vì grader**: mô hình trả phân số chưa rút
   gọn đạt 0% dưới string grading nhưng 100% dưới numeric; mô hình trả
   thập phân 2 chữ số thắng nó dưới string (30% > 0%) nhưng thua dưới
   numeric (70% < 100%) và lại hoà 100% dưới dung sai/làm tròn — dung
   sai xoá luôn khác biệt thật giữa hai mô hình. So sánh hai bài báo
   dùng grader khác nhau là so hai thước đo khác nhau.
5. **Mỗi họ grader mù một họ dạng bề mặt riêng**: numeric mù boxed
   (0% mô hình boxed), expression mù % (từ chối oan 7 ca `50%`),
   percent_aware mù biểu thức (35 ca). Chỉ bản kết hợp `full` đạt
   0/0 trên census này — nhưng đó là census tự dựng theo đúng các dạng
   nó xử lý, không phải bằng chứng nó đúng trên đáp án thật (căn bậc
   hai, log, khoảng, nhiều đáp án… chưa có trong đồ chơi).
6. **Bug sao chép gần như không chết**: bug bị sao vào k repo, mỗi bản
   sao được sửa với xác suất p/kỳ, sau 4 kỳ: k=25, p=1/20 → kỳ vọng
   còn 20,36 bản sao lỗi, P(còn ≥1) ≈ 100%; ngay cả p=1/5 vẫn còn kỳ
   vọng 10,24 bản. Sửa ở một repo không sửa hệ sinh thái — đúng cơ chế
   "sao chép, hiếm khi sửa" mà abstract mô tả.
7. **Parser biểu thức an toàn thay được `eval()` cho nhu cầu chấm số**:
   nhận `1+1`, `2**10` (exact Fraction), từ chối `__import__('os')`,
   `open('x')`, comprehension, `().__class__`, `eval('1')` — bề mặt
   thực thi code bị đóng mà vẫn chấm được biểu thức số học.

## Chạy

```bash
PYTHONPATH=. python3 -m unittest discover -s tests   # 18 test
PYTHONPATH=. python3 benchmarks/bench.py             # 6 bảng
```

Thư viện chuẩn thuần, không phụ thuộc ngoài.

## English summary

Exact toy model (Fraction arithmetic, no floats) of answer graders in
LLM math-reasoning repositories, inspired by the abstract of
arXiv:2612.39009. Over a 202-row census of answer surface forms (human
acceptance 67.8%), eleven grader families accept 9.9%–67.8% of the same
answers; exact graders never false-accept but false-reject up to
117/137 correct answers, tolerance buys acceptance only with false
accepts and cannot fix format blindness, model rankings flip purely by
grader choice, and a bug copied into 25 rarely-edited repositories
survives with probability ≈100% after 4 periods. A safe AST expression
parser replaces eval() for numeric grading. This lab does not reproduce
the paper's repositories, graders, or measurements.
