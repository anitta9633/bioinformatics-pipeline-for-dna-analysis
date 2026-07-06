from django import forms
from .models import Dna_Analysis

class DNAUploadForm(forms.ModelForm):
    class Meta:
        model = Dna_Analysis
        fields = ['user', 'upload_file']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['user'].required = False
