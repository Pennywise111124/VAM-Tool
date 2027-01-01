package ai.basic.x1.usecase.vam;

import java.util.List;

/** Thay lớp thật khi chạy ThuQc, để không phải dựng cả backend. Giữ đúng danh sách CARRIED của lớp thật. */
class VamLabelUseCase {
    static final List<String> CARRIED = List.of("attributes", "z");
}
