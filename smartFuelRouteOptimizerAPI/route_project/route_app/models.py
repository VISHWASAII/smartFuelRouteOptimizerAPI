# models.py
from django.db import models

class FuelStation(models.Model):
    opis_id      = models.IntegerField()
    name         = models.CharField(max_length=200)
    address      = models.CharField(max_length=300)
    city         = models.CharField(max_length=100)
    state        = models.CharField(max_length=10)
    rack_id      = models.IntegerField(null=True, blank=True)
    retail_price = models.FloatField()
    latitude     = models.FloatField(null=True, blank=True)
    longitude    = models.FloatField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=['latitude', 'longitude'])]

    def __str__(self):
        return f"{self.name} - ${self.retail_price}"