from django.urls import re_path, include
from rest_framework import routers

# from Core.views import BaseAuthView, CurrentUserView
from Core.views import SocKpiView, soc_kpi_dashboard

router = routers.DefaultRouter(trailing_slash=False)
# router.register(r'api/login/account', BaseAuthView, basename="BaseAuth")
# router.register(r'api/currentUser', CurrentUserView, basename="CurrentUser")
router.register(r'api/soc/kpi', SocKpiView, basename="SocKpi")


urlpatterns = [
    re_path(r'^dashboard/soc-kpi$', soc_kpi_dashboard, name="soc_kpi_dashboard"),
    re_path(r'^', include(router.urls)),
]
from Lib.montior import MainMonitor

MainMonitor().start()
