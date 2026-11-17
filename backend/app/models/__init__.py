# =====================================================================
# models 包：每个业务域一个文件（user.py、catalog.py、booking.py、review.py），在这里统一导出。
# 其他地方只需要写 from app.models import User，不用记模型具体在哪个文件。
#
# 另一个作用：SQLAlchemy 要求有关系（relationship）的模型在第一次查询前都已经 import 过，
# 否则 relationship("FlightBooking") 这种按名字引用会找不到类。全部在这里 import 一遍就不会漏。
#
# 16 张表全部有了：users、产品 7 张、订单 6 张（含关联表 booking_travelers）、reviews；
# 另有只读的视图模型 PackageStats。
# =====================================================================

from app.models.booking import (Booking, FlightBooking, HotelBooking, PackageBooking, Payment, Traveler,
                                booking_travelers)
from app.models.catalog import (Airline, Destination, Flight, Hotel, PackageSchedule, PackageStats,
                                RoomType, TourPackage)
from app.models.review import Review
from app.models.user import User

# __all__ 列出这个包对外提供的名字
__all__ = [
    "User",
    "Destination", "Airline", "Flight", "Hotel", "RoomType", "TourPackage", "PackageSchedule",
    "PackageStats",
    "Booking", "FlightBooking", "HotelBooking", "PackageBooking", "Traveler", "booking_travelers", "Payment",
    "Review",
]
