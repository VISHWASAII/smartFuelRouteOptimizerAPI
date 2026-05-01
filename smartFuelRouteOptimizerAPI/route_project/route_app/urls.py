from django.urls import path
from .views import route_view
from route_app.views import route_view, map_view

urlpatterns = [
    path('api/route/', route_view),
    path('map/', map_view)
]