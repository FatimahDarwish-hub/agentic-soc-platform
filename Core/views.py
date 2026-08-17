import datetime
import json

from django.shortcuts import render
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.serializers import AuthTokenSerializer
from rest_framework.generics import UpdateAPIView, DestroyAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from Core.Handle.currentuser import CurrentUser
from Core.kpi import query_kpi_range
from Lib.api import data_return
from Lib.baseview import BaseView
from Lib.configs import BASEAUTH_MSG_ZH, BASEAUTH_MSG_EN, CODE_MSG_ZH, CODE_MSG_EN, EXPIRE_MINUTES
from Lib.log import logger


class BaseAuthView(ModelViewSet, UpdateAPIView, DestroyAPIView):
    queryset = []
    serializer_class = AuthTokenSerializer
    authentication_classes = []
    permission_classes = [AllowAny]

    def create(self, request, pk=None, **kwargs):

        null_response = {"status": "error", "type": "account", "currentAuthority": "guest",
                         "token": "forguest"}

        # Get encrypted password and decrypt it
        username = request.data.get('username')
        password = request.data.get('password')

        try:
            serializer = AuthTokenSerializer(data={"username": username, "password": password})
            if serializer.is_valid():
                token, created = Token.objects.get_or_create(user=serializer.validated_data['user'])
                time_now = datetime.datetime.now()
                if created or token.created < time_now - datetime.timedelta(minutes=EXPIRE_MINUTES):
                    # Update creation time to keep token valid
                    token.delete()
                    token = Token.objects.create(user=serializer.validated_data['user'])
                    token.created = time_now
                    token.save()
                null_response['status'] = 'ok'
                null_response['currentAuthority'] = 'admin'  # Currently in single-user mode, default is admin
                null_response['token'] = token.key
                context = data_return(201, null_response, BASEAUTH_MSG_ZH.get(201), BASEAUTH_MSG_EN.get(201))
                return Response(context)
            else:
                context = data_return(301, null_response, BASEAUTH_MSG_ZH.get(301), BASEAUTH_MSG_EN.get(301))
                return Response(context)
        except Exception as E:
            logger.exception(E)
            context = data_return(301, null_response, BASEAUTH_MSG_ZH.get(301), BASEAUTH_MSG_EN.get(301))
            return Response(context)


class CurrentUserView(BaseView):
    def list(self, request, **kwargs):
        """Query host information in the database"""
        user = request.user
        user_info = CurrentUser.list(user)
        context = data_return(301, user_info, BASEAUTH_MSG_ZH.get(301), BASEAUTH_MSG_EN.get(301))
        return Response(context)


def _parse_kpi_query_params(request):
    end_str = request.GET.get('end') or request.query_params.get('end')
    start_str = request.GET.get('start') or request.query_params.get('start')
    severity = request.GET.get('severity') or request.query_params.get('severity')

    end_date = datetime.datetime.strptime(end_str, "%Y-%m-%d").date() if end_str else datetime.date.today()
    start_date = datetime.datetime.strptime(start_str, "%Y-%m-%d").date() if start_str else end_date - datetime.timedelta(days=6)
    return start_date, end_date, severity


class SocKpiView(BaseView):
    def list(self, request, **kwargs):
        start_date, end_date, severity = _parse_kpi_query_params(request)
        result = query_kpi_range(start_date, end_date, severity)
        context = data_return(200, result, CODE_MSG_ZH.get(200), CODE_MSG_EN.get(200))
        return Response(context)


def soc_kpi_dashboard(request):
    start_date, end_date, severity = _parse_kpi_query_params(request)
    result = query_kpi_range(start_date, end_date, severity)
    return render(request, "soc_kpi_dashboard.html", {
        "kpi_data_json": json.dumps(result),
        "start": result["start"],
        "end": result["end"],
    })
