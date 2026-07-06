from django.db import models
from django.contrib.auth.models import User


class User_Details(models.Model):
    register_number = models.CharField(max_length=100)
    name = models.CharField(max_length=50)
    email = models.EmailField(max_length=100)
    phone = models.CharField(max_length=15)
    place = models.CharField(max_length=100)
    age = models.PositiveIntegerField()
    gender = models.CharField(max_length=10)
    health_status = models.CharField(max_length=100)




class Dna_Analysis(models.Model):
    user = models.ForeignKey(User_Details, on_delete=models.CASCADE)

    upload_file = models.FileField(upload_to='dna_files/')

    # Pipeline Output Fields
    fastqc_report = models.TextField(null=True, blank=True)
    alignment_file = models.FileField(upload_to="outputs/", null=True, blank=True)
    gene_prediction_file = models.FileField(upload_to="outputs/", null=True, blank=True)
    blast_output_file = models.FileField(upload_to="outputs/", null=True, blank=True)
    annotation_report = models.TextField(null=True, blank=True)

    status = models.CharField(max_length=50, default="Pending")
    pathogenicity_report = models.TextField(blank=True, null=True)

    # Original fields (kept for compatibility)
    report = models.TextField(null=True, blank=True)
    summarization = models.CharField(max_length=1000, null=True, blank=True)
    date = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"Analysis {self.id} for {self.user.name}"
