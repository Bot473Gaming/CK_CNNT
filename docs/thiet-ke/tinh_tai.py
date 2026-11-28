"""Tính tải đăng ký học phần (SV1). Chạy: python docs/thiet-ke/tinh_tai.py"""
import math


def requests_per_second(students: int, req_per_student: int, window_s: int) -> float:
    """Tải trung bình = tổng request / cửa sổ thời gian."""
    return students * req_per_student / window_s


def required_instances(rps: float, rps_per_instance: float, headroom: float = 0.3) -> int:
    """Số instance cần = ceil(rps * (1 + headroom) / rps_per_instance)."""
    return math.ceil(rps * (1 + headroom) / rps_per_instance)


def extrapolate(measured_rps: float, measured_students_equiv: int, target_students: int) -> float:
    """Suy rộng tuyến tính: tải của target_students nếu mỗi SV hoạt động như một VU đã đo."""
    return measured_rps * target_students / measured_students_equiv


SCENARIOS = {"A (rải 10 phút)": 600, "B (dồn 30 giây)": 30}

if __name__ == "__main__":
    for name, window in SCENARIOS.items():
        rps = requests_per_second(3000, 3, window)
        print(f"Kịch bản {name}: {rps:.1f} req/s")
