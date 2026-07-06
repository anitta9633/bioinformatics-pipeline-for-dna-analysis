import random
import smtplib

from django.contrib import messages
from django.contrib.auth import authenticate
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User, Group
from django.views.decorators.cache import never_cache

from .models import *
from .forms import DNAUploadForm
from .pipeline import run_full_pipeline
from django.core.files import File
import os


# Create your views here.
def home(request):
    return render(request,'home.html')

from django.contrib.auth import login as auth_login,logout as auth_logout

def login(request):
    if request.method == "GET":
        request.session.pop("show_otp", None)
        request.session.pop("otp", None)
        request.session.pop("otp_user", None)
        request.session.pop("otp_attempts", None)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "back":
            request.session.pop("show_otp", None)
            request.session.pop("otp", None)
            request.session.pop("otp_user", None)
            request.session.pop("otp_attempts", None)
            return redirect('login')
        # -------- LOGIN STEP --------
        elif action == "login":
            username = request.POST['username']
            password = request.POST['password']

            user = authenticate(request, username=username, password=password)

            if user is not None:
                # Generate OTP
                otp = random.randint(1000, 9999)

                # Store session data
                request.session['otp_user'] = username
                request.session['otp'] = str(otp)
                request.session['otp_attempts'] = 0
                request.session['show_otp'] = True

                # -------- SEND EMAIL (UNCHANGED METHOD) --------
                server = smtplib.SMTP('smtp.gmail.com', 587)
                server.starttls()
                server.login("safedore3@gmail.com", "yqqlwlyqbfjtewam")

                subject = "Login OTP"
                body = f"Your login OTP is {otp}"
                msg = f"Subject: {subject}\n\n{body}"

                server.sendmail("safedore3@gmail.com", user.email, msg)
                server.quit()

                messages.success(request, "OTP sent to your email")
                return render(request, 'login.html', {'show_otp': True})

            else:
                messages.error(request, 'Username or password incorrect')
                return redirect('login')

        # -------- OTP VERIFY STEP --------
        elif action == "verify":
            entered_otp = request.POST.get("otp")
            session_otp = request.session.get("otp")
            username = request.session.get("otp_user")

            if not session_otp or not username:
                messages.error(request, "Session expired. Please login again.")
                return redirect('login')

            attempts = request.session.get("otp_attempts", 0)

            if attempts >= 3:
                request.session.flush()
                messages.error(request, "Too many failed attempts")
                return redirect('login')

            if entered_otp == session_otp:
                user = User.objects.get(username=username)

                # LOGIN ONLY AFTER OTP SUCCESS
                auth_login(request, user)

                # Clear session
                request.session.pop("otp", None)
                request.session.pop("otp_user", None)
                request.session.pop("otp_attempts", None)
                request.session.pop("show_otp", None)

                messages.success(request, "Login successful!")

                # -------- ROLE BASED REDIRECT --------
                if user.is_superuser or user.groups.filter(name='Admin').exists():
                    return redirect('admin_home')
                    # return render(request, 'admin_home.html', {'user': user, 'group': 'Admin'})

                elif user.groups.filter(name='Doctor').exists():
                    user_profile = Doctor.objects.get(USER_ID=user)
                    request.session['profile_id'] = user_profile.id
                    return render(request, 'doctor_home.html', {'user': user_profile, 'group': 'Doctor'})

                elif user.groups.filter(name='Lab').exists():
                    user_profile = Lab.objects.get(USER_ID=user)
                    request.session['profile_id'] = user_profile.id
                    return render(request, 'lab_home.html', {'user': user_profile, 'group': 'Lab'})

                else:
                    messages.error(request, 'User role not assigned')
                    return redirect('login')

            else:
                request.session['otp_attempts'] = attempts + 1
                messages.error(request, "Invalid OTP")
                return render(request, 'login.html', {'show_otp': True})

    return render(request, 'login.html')

# def login(request):
#     if request.method == "POST":
#         username = request.POST['username']
#         password = request.POST['password']
#
#         user = authenticate(request, username=username, password=password)
#
#         if user is not None:
#             auth_login(request, user)
#             request.session['user_id'] = user.id
#
#
#             if user.is_superuser or user.groups.filter(name='Admin').exists():
#                 return render(request, 'admin_home.html', {'user': user, 'group': 'Admin'})
#
#             elif user.groups.filter(name='Doctor').exists():
#                 user_profile = Doctor.objects.get(USER_ID=user)
#                 request.session['profile_id'] = user_profile.id
#                 return render(request, 'doctor_home.html', {'user': user_profile, 'group': 'Doctor'})
#
#
#             elif user.groups.filter(name='Lab').exists():
#                 user_profile = Lab.objects.get(USER_ID=user)
#                 request.session['profile_id'] = user_profile.id
#                 return render(request, 'lab_home.html', {'user': user_profile, 'group': 'Lab'})
#
#             else:
#                 messages.error(request, 'User role not assigned')
#                 return redirect('login')
#
#         else:
#             messages.error(request, 'Username or password incorrect')
#
#     return render(request, 'login.html')
# ==== Admin=============================================================

@login_required
@never_cache
def admin_home(request):
    return render(request, 'admin_home.html')



@login_required
@never_cache
def admin_manage_user_details(request):
    if request.method == 'POST':
        name = request.POST['name']
        email = request.POST['email']
        phone = request.POST['phone']
        place = request.POST['place']
        age = request.POST['age']
        gender = request.POST['gender']
        health_status = request.POST['health_status']

        User_Details.objects.create( name=name, email=email, phone=phone,place=place,age=age,gender=gender,health_status=health_status)

        messages.success(request, 'registration successfull')
        return redirect('admin_manage_user_details')
    return render(request,'admin_manage_user_details.html')

@login_required
@never_cache
def admin_view_users(request):
    users=User_Details.objects.all()
    return render(request, 'admin_view_users.html',{'users':users})

def otp(request):
    return render(request, 'otp.html')

# def logout(request):
#     return render(request, 'logout.html')

@never_cache
def logout_web(request):
    auth_logout(request)
    request.session.flush()
    return redirect('home')




# def admin_add_doctor(request):
#     if request.method == 'POST':
#         doctor_name = request.POST.get('doctor_name')
#         email = request.POST.get('email')
#         phone = request.POST.get('phone')
#         username = request.POST.get('username')
#         password = request.POST.get('password')
#         place = request.POST.get('place')
#         specialization = request.POST.get('specialization')
#         photo = request.FILES.get('photo')
#
#         if User.objects.filter(username=username).exists():
#             messages.error(request, 'Username already exists')
#             return redirect('admin_add_doctor')
#
#         user = User.objects.create_user(username=username, password=password)
#
#         group = Group.objects.get(name='Doctor')
#         user.groups.add(group)
#
#         # ✅ FIXED HERE
#         Doctor.objects.create(
#             USER_ID=user,
#             doctor_name=doctor_name,
#             email=email,
#             phone=phone,
#             place=place,
#             specialization=specialization,
#             photo=photo
#         )
#
#         messages.success(request, 'Registration successful')
#         return redirect('admin_add_doctor')
#
#     doctors = Doctor.objects.all()
#     return render(request, 'admin_add_doctor.html', {'doctors': doctors})
#
# # def admin_view_complaint(request):
# #     return render(request,'admin_view_complaint.html')
# #
# # def admin_reply_complaint(request):
# #     return render(request,'admin_reply_complaint.html')
#
# # ==== Doctor=============================================================
#
#
# # def doctor_home(request):
#     return render(request, 'doctor_home.html')
#
# def doctor_view_profile(request):
#     return render(request, 'doctor_view_profile.html')
#
# def doctor_add_user(request):
#     return render(request, 'doctor_add_user.html')
#
# def doctor_view_users(request):
#     return render(request, 'doctor_view_users.html')
#
# def doctor_edit_users(request):
#     return render(request, 'doctor_edit_users.html')
#
# def doctor_send_complaints(request):
#     return render(request,'doctor_send_complaints.html')


# ==== Laboratory=============================================================


# def lab_home(request):
#     return render(request, 'lab_home.html')
#
# def lab_view_profile(request):
#
#     return render(request, 'lab_view_profile.html')
#
# def lab_view_test_request(request):
#     return render(request, 'lab_view_test_request.html')
#
# def lab_status_update(request):
#     return render(request, 'lab_status_update.html')
#
# def lab_send_complaint(request):
#     return render(request,'lab_send_complaint.html')
def upload_dna(request):
    """Handle DNA sequence file upload and pipeline execution"""
    user_id = request.GET.get('user_id')
    user_obj = None
    if user_id:
        user_obj = get_object_or_404(User_Details, id=user_id)

    if request.method == "POST":
        form = DNAUploadForm(request.POST, request.FILES)
        
        # If user_id was passed in GET, manually set it if the form's user field is missing/hidden
        if user_obj and 'user' not in request.POST:
            # We'll handle this by creating a form copy or just adding it to the validated data
            pass 

        if form.is_valid():
            uploaded_file = request.FILES.get('upload_file')
            if uploaded_file:
                ext = os.path.splitext(uploaded_file.name)[1].lower()
                valid_extensions = ['.fasta', '.fa', '.fastq', '.fq', '.txt', '.dna']
                if ext not in valid_extensions:
                    messages.error(request, f"Invalid file type: {ext}. Please upload a DNA sequence file (.fasta, .fastq, .txt)")
                    return render(request, 'upload_dna.html', {'form': form, 'user_obj': user_obj})

            analysis = form.save(commit=False)
            if user_obj:
                analysis.user = user_obj
            analysis.status = "Running"
            analysis.save()

            try:
                input_path = analysis.upload_file.path
                print(f"Starting pipeline for analysis ID: {analysis.id}")
                results = run_full_pipeline(input_path, analysis.id)

                # Update model with results
                analysis.fastqc_report = results.get("fastqc_report", "Not generated")
                analysis.annotation_report = results.get("annotation_report", "Not generated")
                analysis.pathogenicity_report = results.get("pathogenicity_report", "Not generated")

                # Helper to save output files
                def _save_file(field, path, filename):
                    if path and os.path.exists(path) and os.path.getsize(path) > 0:
                        try:
                            with open(path, "rb") as f:
                                field.save(filename, File(f), save=False)
                        except Exception as e:
                            print(f"Error saving {filename}: {e}")

                _save_file(analysis.alignment_file, results.get("alignment_file"), f"alignment_{analysis.id}.fasta")
                _save_file(analysis.gene_prediction_file, results.get("gene_prediction_file"), f"genes_{analysis.id}.faa")
                _save_file(analysis.blast_output_file, results.get("blast_output_file"), f"blast_{analysis.id}.tsv")

                analysis.status = "Completed"
                analysis.save()
                messages.success(request, "Analysis completed successfully!")
                return redirect('view_dna_results', analysis_id=analysis.id)

            except Exception as e:
                analysis.status = "Failed"
                analysis.fastqc_report = f"Pipeline error: {str(e)}"
                analysis.save()
                messages.error(request, f"Analysis failed: {str(e)}")
                return redirect('view_dna_results', analysis_id=analysis.id)
    else:
        user_id = request.GET.get('user_id')
        initial_data = {}
        if user_id:
            initial_data['user'] = user_id
        form = DNAUploadForm(initial=initial_data)
    
    return render(request, 'upload_dna.html', {'form': form, 'user_obj': user_obj})

def view_dna_results(request, analysis_id):
    """Display comprehensive analysis results"""
    analysis = get_object_or_404(Dna_Analysis, id=analysis_id)
    return render(request, 'dna_results.html', {'analysis': analysis})
