from django.urls import path
from .views import Detectimages,get_detection

urlpatterns = [
    path('upload/',Detectimages,name = 'upload-detection'),
    path('detect/',get_detection,name = 'get-detection'),
]