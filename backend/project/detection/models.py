from django.db import models

# Create your models here.
class datas(models.Model):
    images = models.ImageField(upload_to='detected_images/')
    