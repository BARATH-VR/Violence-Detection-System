from django.shortcuts import render

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import datas_serializer
from .models import datas
from rest_framework.decorators import api_view,permission_classes
from django.http import JsonResponse 

@api_view(['POST'])
def Detectimages(request):
    if request.method == 'POST':
        serializer = datas_serializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data,status=status.HTTP_201_CREATED)
        return Response(serializer.errors,status=status.HTTP_400_BAD_REQUEST)
    
def get_detection(request):
    detect = datas.objects.all()
    serializer = datas_serializer(detect,many=True)
    return JsonResponse(serializer.data,safe=False)
