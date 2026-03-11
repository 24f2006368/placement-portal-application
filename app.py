# CAMPHIRE PLACEMENT PORTAL APP -

#All the imports needed for the working of app

from flask import Flask, render_template, redirect, request, session, url_for
from extensions import db
from model import *

#for time and stuff
from datetime import datetime,date

#for the resume upload 
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.debug = True
app.config['SECRET_KEY'] = 'super_secret_key_change_this_later' # Required to use Flask sessions
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///placement_portal.sqlite3'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize the database with the app
db.init_app(app)

#--------------------------------------------------------------------------------------------------
# Controller for the application and App running 

# Defining different ROUTES for the app

# Landing page for the application 
@app.route("/")
def index():
    return render_template("index.html")   #when '/' acts as route we render the landing page as index.html

# Login route
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")  #fetching data from the user 
        pwd = request.form.get("pwd")
        
        # Find user in the database 
        this_user = User.query.filter_by(email=email).first()   
        
        # --- early situation of login failure ---
        if not this_user:
            return render_template("nodata.html")
            
        if this_user.password != pwd:
            return render_template("incorrect_password.html")
            
        if this_user.blocked:
            return "<h1>Your account has been blocked. Contact admin.</h1>"
        # ---------------------------------------------------
        
        # --- START SESSION status SAVING ---
        session['user_id'] = this_user.id
        session['role'] = this_user.role
        session['username'] = this_user.username
        # ----------------------------------------------------

        # Redirecting users on the basis of their roles 
        if this_user.role == "admin":
            return redirect(url_for("admin_dashboard"))
        
        if this_user.role == "company":
            # Check if company is approved
            if this_user.company_profile and not this_user.company_profile.approved:
                return "<h1>Your company registration is pending admin approval.</h1>"
            return redirect(url_for("company_dashboard", id=this_user.id))
        
        if this_user.role == "student":
            return redirect(url_for("student_dashboard", id=this_user.id))
            
    return render_template("login.html")

#-------------------------------------------------------------------------------------------------------

#Registration of users 
#Register as Student firstly 
@app.route("/register", methods=["GET", "POST"]) #/register will represent student registration by default
def register_student():

    if request.method == "POST":
        username = request.form.get("username")
        email = request.form.get("email")
        pwd = request.form.get("pwd")
        # Check if user exists
        user_name = User.query.filter_by(username=username).first()
        user_email = User.query.filter_by(email=email).first()

        if user_name or user_email:
            return render_template("already.html")
        # Create student user
        new_user = User(username=username, email=email,password=pwd,role="student")

        db.session.add(new_user)
        db.session.commit()

        # Create student profile
        department = request.form.get("department")
        phone = request.form.get("phone")
        student_profile = StudentProfile(user_id=new_user.id,department=department,phone=phone)

        db.session.add(student_profile)
        db.session.commit()

        return redirect(url_for("login"))

    return render_template("register_student.html")

#Routing for the registration of a company -----------

@app.route("/register/company", methods=["GET", "POST"])
def register_company():

    if request.method == "POST":
        username = request.form.get("username")
        email = request.form.get("email")
        pwd = request.form.get("pwd")
        user_email = User.query.filter_by(email=email).first()
        if user_email:
            return render_template("already.html")

        # Create company user
        new_user = User(username=username,email=email,password=pwd, role="company" )

        db.session.add(new_user)
        db.session.commit()
        website = request.form.get("website")
        hr_contact = request.form.get("hr_contact")
        company_profile = CompanyProfile(
            user_id=new_user.id,website=website,hr_contact=hr_contact)
        db.session.add(company_profile)
        db.session.commit()

        return redirect(url_for("login"))

    return render_template("register_company.html")


# Logout route (Added so users can clear their session)
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login")) #return to login page 

# ------------------------------------------------------------------------------------------
# DASHBOARD FOR ADMIN, COMPANY AND STUDENTS


# EVERYTHING RELATED TO ADMIN DASHBOARD ---------------------------------

@app.route("/admin/dashboard")
def admin_dashboard():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for("login"))
    
    # Calculate statistics
    total_students = StudentProfile.query.count()  #this provides the total number of students registered
    total_companies = CompanyProfile.query.count()
    total_drives = JobPost.query.count()
    total_applications = Application.query.count() #total no of applications, we did query to get count 
    stats = {
        'total_students': total_students,
        'total_companies': total_companies,
        'total_drives': total_drives,
        'total_applications': total_applications
    }
    
    # Defining pending approvals 
    pending_companies = CompanyProfile.query.filter_by(approved=False).all()
    pending_drives = JobPost.query.filter_by(approved=False).all()  
    # to get all students and companies
    all_students = StudentProfile.query.all()
    all_companies = CompanyProfile.query.all()
    # to get all drives
    all_drives = JobPost.query.all()
    # we query recent applications (last 10 applied)
    recent_applications = Application.query.order_by(Application.applied_on.desc()).limit(10).all() 
    
    return render_template(
        "admin_dashboard.html",
        stats=stats,
        pending_companies=pending_companies,
        pending_drives=pending_drives,
        all_students=all_students,
        all_companies=all_companies,
        all_drives=all_drives,
        recent_applications=recent_applications
    )

# Company Approval Routes for admin
@app.route("/admin/approve/company/<int:id>")
def approve_company(id):
    if session.get("role") != "admin":   #at first check if the user is admin, so other user cant get access of admin dasboard
        return redirect(url_for("login"))
    company = CompanyProfile.query.get(id)
    if company:
        company.approved = True
        db.session.commit()
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/reject/company/<int:id>")
def reject_company(id):
    if session.get("role") != "admin":
        return redirect(url_for("login")) 
    company = CompanyProfile.query.get(id)
    if company:
        # Delete the company profile and user from data base , as it is rejected
        user = company.user
        db.session.delete(company)
        db.session.delete(user)
        db.session.commit()
    return redirect(url_for("admin_dashboard"))

# defining Drive Approval Routes
@app.route("/admin/approve/drive/<int:id>")
def approve_drive(id):                      #it allows the drive from company to be seen by the students 
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    
    drive = JobPost.query.get(id)
    if drive:
        drive.approved = True
        db.session.commit()
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/reject/drive/<int:id>")
def reject_drive(id):                     #deletes the drive proposed by company
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    
    drive = JobPost.query.get(id)
    if drive:
        db.session.delete(drive)
        db.session.commit()
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/close/drive/<int:id>")
def close_drive(id):                     #the status of drive get closed, it remains in database
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    
    drive = JobPost.query.get(id)
    if drive:
        drive.status = "closed"
        db.session.commit()
    return redirect(url_for("admin_dashboard"))

# BLACKLIST  - Block/Unblock Routes for Students
@app.route("/admin/block/student/<int:id>")
def block_student(id):
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    
    user = User.query.get(id)
    if user and user.role == "student":
        user.blocked = True
        db.session.commit()
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/unblock/student/<int:id>")
def unblock_student(id):
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    
    user = User.query.get(id)
    if user and user.role == "student":
        user.blocked = False  #UPDATING the boolean value of blocked in database
        db.session.commit()
    return redirect(url_for("admin_dashboard"))

#Blacklist for companies

@app.route("/admin/block/company/<int:id>")
def block_company(id):
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    
    user = User.query.get(id)
    if user and user.role == "company":
        user.blocked = True
        db.session.commit()
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/unblock/company/<int:id>")
def unblock_company(id):
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    
    user = User.query.get(id)
    if user and user.role == "company":
        user.blocked = False
        db.session.commit()
    return redirect(url_for("admin_dashboard"))

# Detailed profile view of Students 

@app.route("/admin/student/details/<int:id>")
def admin_student_details(id):
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    
    user = User.query.get(id)
    if not user or user.role != "student":
        return "<h1>Student not found</h1>"
    
    student = user.student_profile
    applications = student.applications
    
    return render_template(
        "admin_student_details.html",
        student=student,
        applications=applications
    )

# Details view for the company

@app.route("/admin/company/details/<int:id>")
def admin_company_details(id):
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    
    user = User.query.get(id)
    if not user or user.role != "company":
        return "<h1>Company not found</h1>"
    
    company = user.company_profile    #company_profile data from database is used 
    drives = company.job_posts
    
    return render_template(
        "admin_company_details.html",
        company=company,
        drives=drives
    )


#Details of the drive placed by company

@app.route("/admin/drive/details/<int:id>")
def admin_drive_details(id):

    if 'user_id' not in session or session.get('role') != "admin":
        return redirect(url_for("login"))
    drive = JobPost.query.get(id)
    applications = drive.applications

# for counting the no of students who applied,rejected, sortlisted and selected in any drive 

    total = len(applications)
    applied = len([a for a in applications if a.status == "applied"])
    shortlisted = len([a for a in applications if a.status == "shortlisted"])
    selected = len([a for a in applications if a.status == "selected"])
    rejected = len([a for a in applications if a.status == "rejected"])
    # --------------------------------

    return render_template(
        "admin_drive_details.html",
        drive=drive,
        applications=applications,
        total=total,
        applied=applied,
        shortlisted=shortlisted,
        selected=selected,
        rejected=rejected
    )
#Students application details 

@app.route("/admin/application/details/<int:id>")
def admin_view_app(id):
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    
    application = Application.query.get(id)
    if not application:
        return "<h1>Application not found</h1>"
    
    return render_template(
        "admin_view_app.html",
        application=application
    )

# Search Routes for students and companies

@app.route("/admin/search/students")
def search_students():
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    
    query = request.args.get("query", "")
    
    # Search in username, email, phone, roll_no
    students = StudentProfile.query.join(User).filter(
        (User.username.like(f"%{query}%")) | 
        (User.email.like(f"%{query}%")) |
        (StudentProfile.phone.like(f"%{query}%")) |
        (StudentProfile.roll_no.like(f"%{query}%"))
    ).all()
    
    return render_template(
        "admin_search_results.html",
        search_type="students",
        query=query,
        results=students
    )

@app.route("/admin/search/companies")
def search_companies():
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    
    query = request.args.get("query", "")
    
    # Search in company name, email
    companies = CompanyProfile.query.join(User).filter(
        (User.username.like(f"%{query}%")) | 
        (User.email.like(f"%{query}%"))
    ).all()
    
    return render_template(
        "admin_search_results.html", #admin_search_results page is rendered when the search tab is used
        search_type="companies",
        query=query,
        results=companies
    )


# Admin View All Placement Analytics
@app.route("/admin/placement_analytics")
def placement_analytics():
    if session.get("role") != "admin":
        return redirect(url_for("login"))
    
    # Overall statistics
    total_students = StudentProfile.query.count()
    total_companies = CompanyProfile.query.filter_by(approved=True).count()
    total_drives = JobPost.query.filter_by(approved=True).count()
    total_applications = Application.query.count()
    
    # Placement statistics
    placed_students = Application.query.filter_by(status='selected').count()
    placement_rate = (placed_students / total_students * 100) if total_students > 0 else 0
    
    # Status breakdown
    status_stats = {
        'applied': Application.query.filter_by(status='applied').count(),
        'shortlisted': Application.query.filter_by(status='shortlisted').count(),
        'interview': Application.query.filter_by(status='interview').count(),
        'selected': Application.query.filter_by(status='selected').count(),
        'rejected': Application.query.filter_by(status='rejected').count()
    }
    
    # Recent placements (selected students)
    recent_placements = Application.query.filter_by(status='selected')\
        .order_by(Application.applied_on.desc()).limit(20).all()
    
    
    return render_template(
        "admin_placement_analytics.html",
        total_students=total_students,
        total_companies=total_companies,
        total_drives=total_drives,
        total_applications=total_applications,
        placed_students=placed_students,
        placement_rate=placement_rate,
        status_stats=status_stats,
        recent_placements=recent_placements
    )



#------------------------------------------------------------------------------------------------------------------

# COMPANY DASHBOARD AND DRIVE MANAGEMENT ROTES AND CONTROLLERS 

@app.route("/company/dashboard/<int:id>")
def company_dashboard(id):
    if 'user_id' not in session or session.get('user_id') != id:
        return redirect(url_for("login"))
    
    # Get the user and company profile
    user = User.query.get(id)
    if not user or user.role != "company":
        return redirect(url_for("login"))
    
    company = user.company_profile
    
    # Get all job posts created by this company
    job_posts = company.job_posts
    
    # Separate into upcoming/open and closed drives
    upcoming_drives = [job for job in job_posts if job.status == "open"]
    closed_drives = [job for job in job_posts if job.status == "closed"]
    
    return render_template(
        "company_dashboard.html",
        user=user,
        company=company,
        upcoming_drives=upcoming_drives,
        closed_drives=closed_drives
    )


#Updating the company profile before creating drives

@app.route("/company/profile", methods=["GET", "POST"])
def company_updt_profile():

    if 'user_id' not in session or session.get('role') != 'company':
        return redirect(url_for("login"))

    user = User.query.get(session['user_id'])
    company = user.company_profile
    if request.method == "POST":
        company.website = request.form.get("website")
        company.hr_contact = request.form.get("hr_contact")
        company.about_company = request.form.get("about_company")
        user.profile_complete = True

        db.session.commit()
        return redirect(url_for("company_dashboard", id=session['user_id']))

    return render_template(
        "company_updt_profile.html",
        company=company
    )





# Create new placement drive 
@app.route("/company/create_drive", methods=["GET", "POST"])
def create_drive():

    if 'user_id' not in session or session.get('role') != 'company':
        return redirect(url_for("login"))

    user = User.query.get(session['user_id'])
    company = user.company_profile

    # PROFILE completion check 
    if not user.profile_complete:
        return render_template(
            "profile_required.html",
            company=company
        )

    if request.method == "POST":

        job_title = request.form.get("job_title")
        job_desc = request.form.get("job_desc")
        skills_required = request.form.get("skills_required")
        salary = request.form.get("salary")
        location = request.form.get("location")
        deadline_str = request.form.get("deadline")

        deadline = None
        if deadline_str:
            deadline = datetime.strptime(deadline_str, "%Y-%m-%d").date() # changing format as per sql database requirement for date

        new_drive = JobPost(
            company_id=company.id,
            job_title=job_title,
            job_desc=job_desc,
            skills_required=skills_required,
            salary=salary,
            location=location,
            deadline=deadline if deadline else None,
            approved=False,
            status="open"
        )

        db.session.add(new_drive)
        db.session.commit()

        return redirect(url_for("company_dashboard", id=session['user_id']))

    return render_template("create_drive.html")

# View drive details and applications
@app.route("/company/drive/<int:drive_id>")
def cmpny_drive_dtls(drive_id):
    if 'user_id' not in session or session.get('role') != 'company':
        return redirect(url_for("login"))
    
    drive = JobPost.query.get(drive_id)
    if not drive:
        return "<h1>Drive not found</h1>"
    
    # Verify this drive belongs to the  company logged in
    user = User.query.get(session['user_id'])
    company = user.company_profile
    
    if drive.company_id != company.id:
        return "<h1>Unauthorized access</h1>"
    
    # Get all applications for this drive
    applications = drive.applications
    
    return render_template(
        "cmpny_drive_dtls.html",
        drive=drive,
        applications=applications
    )

# Update application status (shortlist/select/reject)
@app.route("/company/application/update/<int:app_id>", methods=["POST"])
def update_application_status(app_id):
    if 'user_id' not in session or session.get('role') != 'company':
        return redirect(url_for("login"))
    
    application = Application.query.get(app_id)
    if not application:
        return redirect(url_for("company_dashboard", id=session['user_id']))
    
    # Verify this application belongs to company's drive
    user = User.query.get(session['user_id'])
    company = user.company_profile
    
    if application.job.company_id != company.id:
        return "<h1>Unauthorized</h1>"
    
    new_status = request.form.get("status")
    
    # Valid status transitions
    valid_statuses = ["applied", "shortlisted", "interview", "selected", "rejected"]
    if new_status not in valid_statuses:
        return "<h1>Invalid status</h1>"
    
    # Update application status
    application.status = new_status
    db.session.commit()
    # Redirect back to drive details
    return redirect(url_for("cmpny_drive_dtls", drive_id=application.job_id))

# View student application details
@app.route("/company/application/<int:app_id>")
def cmpny_view_app(app_id):
    if 'user_id' not in session or session.get('role') != 'company':
        return redirect(url_for("login"))
    
    application = Application.query.get(app_id)
    if not application:
        return "<h1>Application not found</h1>"
    
    # Verify access
    user = User.query.get(session['user_id'])
    company = user.company_profile
    
    if application.job.company_id != company.id:
        return "<h1>Unauthorized</h1>"
    
    return render_template(
        "cmpny_view_app.html",
        application=application
    )

# Edit/Update drive details by company
@app.route("/company/drive/edit/<int:drive_id>", methods=["GET", "POST"])
def edit_drive(drive_id):
    if 'user_id' not in session or session.get('role') != 'company':
        return redirect(url_for("login"))
    
    drive = JobPost.query.get(drive_id)
    if not drive:
        return "<h1>Drive not found</h1>"
    
    # Verify ownership
    user = User.query.get(session['user_id'])
    company = user.company_profile
    
    if drive.company_id != company.id:       #only company who created the drive can access the drive 
        return "<h1>Unauthorized</h1>"
    
    if request.method == "POST":
        # Update drive details
        drive.job_title = request.form.get("job_title")
        drive.job_desc = request.form.get("job_desc")
        drive.skills_required = request.form.get("skills_required")
        drive.salary = request.form.get("salary")
        drive.location = request.form.get("location")
        deadline_str = request.form.get("deadline")
        deadline = None
        if deadline_str:
            deadline = datetime.strptime(deadline_str, "%Y-%m-%d").date() # this process helps to match the format of the sql database date 
        drive.deadline = deadline
        
        db.session.commit()
        
        return redirect(url_for("cmpny_drive_dtls", drive_id=drive_id))
    
    return render_template("edit_drive.html", drive=drive)

# Close/Delete drive 
@app.route("/company/drive/close/<int:drive_id>")
def company_close_drive(drive_id):
    if 'user_id' not in session or session.get('role') != 'company':
        return redirect(url_for("login"))
    drive = JobPost.query.get(drive_id)
    if drive:
        user = User.query.get(session['user_id'])
        company = user.company_profile

        if drive.company_id == company.id:
            drive.status = "closed"
            db.session.commit()
    
    return redirect(url_for("company_dashboard", id=session['user_id']))


#-------------------------------------------------------------------------------------------------------------------------

#STUDENT DASHBOARD controller and all routes 

# Configure upload folder for resumes
UPLD_FLDR = 'static/resumes'
EXTENSIONS = {'pdf', 'doc', 'docx'}

app.config['UPLOAD_FOLDER'] = UPLD_FLDR

# Create upload folder if it doesn't exist
os.makedirs(UPLD_FLDR, exist_ok=True)

def allowed_file(filename):
    return filename.endswith((".pdf", ".doc", ".docx"))


# Student Dashboard Route
@app.route("/student/dashboard/<int:id>")
def student_dashboard(id):
    if 'user_id' not in session or session.get('user_id') != id or session.get('role') != 'student':
        return redirect(url_for("login"))
    
    user = User.query.get(id)
    if not user or user.role != 'student':
        return redirect(url_for("login"))
    
    student = user.student_profile
    if not student:
        return redirect(url_for("login"))
    
    # Get statistics of different status of application
    applications = Application.query.filter_by(student_id=student.id).all()
    stats = {
        'total_drives': JobPost.query.filter_by(approved=True, status='open').count(),
        'applied': len([app for app in applications if app.status == 'applied']),
        'shortlisted': len([app for app in applications if app.status == 'shortlisted']),
        'selected': len([app for app in applications if app.status == 'selected'])
    }
    
    # view the approved organizations
    organizations = CompanyProfile.query.filter_by(approved=True).all()
    
    # the recent applications (last 5) by the student
    recent_applications = Application.query.filter_by(student_id=student.id)\
        .order_by(Application.applied_on.desc()).limit(5).all()
    
    # view the current active drives (limit 6)
    current_drives = JobPost.query.filter_by(approved=True, status='open')\
        .order_by(JobPost.deadline).limit(6).all()
    
    #view the changes in status as notification
    notifications = Application.query.filter(
    Application.student_id == student.id,
    Application.status.in_(["shortlisted", "selected", "rejected"])).order_by(Application.applied_on.desc()).limit(5).all()
    
    return render_template(
        "student_dashboard.html",
        student=student,
        stats=stats,
        organizations=organizations,
        recent_applications=recent_applications,
        current_drives=current_drives,
        notifications=notifications
    )


# Student Profile Update Route
@app.route("/student/update_profile", methods=["GET", "POST"])
def stdnt_updt_profile():
    if 'user_id' not in session or session.get('role') != 'student':
        return redirect(url_for("login"))
    
    user = User.query.get(session['user_id'])
    student = user.student_profile
    
    if request.method == "POST":
        # Update student profile
        student.phone = request.form.get("phone")
        student.roll_no = request.form.get("roll_no")
        student.department = request.form.get("department")
        student.graduation_year = request.form.get("graduation_year")
        student.cgpa = request.form.get("cgpa")
        student.skills = request.form.get("skills")
        
        # For the function of resume upload
        if 'resume' in request.files:
            file = request.files['resume']
            if file and file.filename != '' and allowed_file(file.filename):
                # Create secure filename with student roll number
                filename = secure_filename(f"{student.roll_no or student.id}_{file.filename}")
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                student.resume_file = filename
        
        # Check if profile is complete
        if (student.phone and student.roll_no and student.department and 
            student.cgpa and student.skills and student.resume_file and 
            student.graduation_year):
            user.profile_complete = True  #updating the status of profile completion 
        
        db.session.commit()
        
        return redirect(url_for("student_dashboard", id=session['user_id']))
    
    return render_template("stdnt_updt_profile.html", student=student)


# Browse/View Drives Route with Search
@app.route("/student/drives")
def view_drives():
    if 'user_id' not in session or session.get('role') != 'student':
        return redirect(url_for("login"))
    
    user = User.query.get(session['user_id'])
    student = user.student_profile
    
    # Get all approved and open drives
    query = JobPost.query.filter_by(approved=True, status='open')
    
    # Apply search filters
    company_filter = request.args.get('company', '').strip()
    position_filter = request.args.get('position', '').strip()
    skills_filter = request.args.get('skills', '').strip()
    if company_filter:
        query = query.join(CompanyProfile).join(User)\
            .filter(User.username.ilike(f'%{company_filter}%'))
    
    if position_filter:
        query = query.filter(JobPost.job_title.ilike(f'%{position_filter}%'))
    
    if skills_filter:
        query = query.filter(JobPost.skills_required.ilike(f'%{skills_filter}%'))
    drives = query.all()
    
    # Get student's applications to check which drives they've already applied to
    my_applications = Application.query.filter_by(student_id=student.id).all()
    
    return render_template(
        "view_drives.html",
        drives=drives,
        my_applications=my_applications,
        student=student
    )


# Drive Details Route
@app.route("/student/drive/<int:drive_id>")
def drive_details(drive_id):
    if 'user_id' not in session or session.get('role') != 'student':
        return redirect(url_for("login"))
    
    user = User.query.get(session['user_id'])
    student = user.student_profile
    
    drive = JobPost.query.get(drive_id)
    if not drive:
        return "<h1>Drive not found</h1>"
    
    # Check if already applied
    application = Application.query.filter_by(
        student_id=student.id,
        job_id=drive_id
    ).first()
    
    already_applied = application is not None
    profile_complete = user.profile_complete
    
    return render_template(
        "drive_details.html",
        drive=drive,
        student=student,
        already_applied=already_applied,
        application=application,
        profile_complete=profile_complete
    )


# Apply for Drive Route
@app.route("/student/apply/<int:drive_id>", methods=["POST"])
def apply_for_drive(drive_id):
    if 'user_id' not in session or session.get('role') != 'student':
        return redirect(url_for("login"))
    
    user = User.query.get(session['user_id'])
    student = user.student_profile
    
    # Check if profile is complete
    if not user.profile_complete:
        return "<h1>Please complete your profile before applying</h1>"
    
    drive = JobPost.query.get(drive_id)
    if not drive or drive.status != 'open':
        return "<h1>This drive is not available for applications</h1>"
    
    # Check if already applied
    existing_application = Application.query.filter_by(
        student_id=student.id,
        job_id=drive_id
    ).first()
    
    if existing_application:         #esnsures no duplicate application
        return "<h1>You have already applied for this drive</h1>"
    
    # Create new application
    new_application = Application(
        student_id=student.id,
        job_id=drive_id,
        status="applied"
    )
    
    db.session.add(new_application)
    db.session.commit()
    
    return redirect(url_for("my_applications"))


# My Applications Route
@app.route("/student/applications")
def my_applications():
    if 'user_id' not in session or session.get('role') != 'student':
        return redirect(url_for("login"))
    
    user = User.query.get(session['user_id'])
    student = user.student_profile
    
    # Get all applications
    query = Application.query.filter_by(student_id=student.id)
    
    # Apply filters
    status_filter = request.args.get('status', '').strip()
    company_filter = request.args.get('company', '').strip()
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    if company_filter:
        query = query.join(JobPost).join(CompanyProfile).join(User)\
            .filter(User.username.ilike(f'%{company_filter}%'))
    
    applications = query.order_by(Application.applied_on.desc()).all()
    
    # Calculate statistics
    stats = {
        'applied': len([app for app in applications if app.status == 'applied']),
        'shortlisted': len([app for app in applications if app.status == 'shortlisted']),
        'selected': len([app for app in applications if app.status == 'selected']),
        'rejected': len([app for app in applications if app.status == 'rejected'])
    }
    
    return render_template(
        "my_applications.html",
        applications=applications,
        student=student,
        stats=stats
    )


# View Company Drives Route
@app.route("/student/company/<int:company_id>/drives")
def view_company_drives(company_id):
    if 'user_id' not in session or session.get('role') != 'student':
        return redirect(url_for("login"))
    
    company = CompanyProfile.query.get(company_id)
    if not company:
        return "<h1>Company not found</h1>"
    
    # Get all approved and open drives for this company
    drives = JobPost.query.filter_by(
        company_id=company_id,
        approved=True,
        status='open'
    ).all()
    
    return render_template(
        "view_company_drives.html",
        company=company,
        drives=drives
    )


# Download Resume Route
@app.route("/student/resume/<int:student_id>")
def download_resume(student_id):
    if 'user_id' not in session:
        return redirect(url_for("login"))
    
    student = StudentProfile.query.get(student_id)
    if not student or not student.resume_file:
        return "<h1>Resume not found</h1>"
    
    # Check if user is authorized (student themselves, admin, or company viewing application)
    user_role = session.get('role')
    user_id = session.get('user_id')
    
    if user_role == 'student' and user_id != student.user_id:
        # Check if the user is a company viewing an application
        if user_role != 'company' and user_role != 'admin':
            return "<h1>Unauthorized</h1>"
    
    from flask import send_from_directory
    return send_from_directory(
        app.config['UPLOAD_FOLDER'],
        student.resume_file,
        as_attachment=True
    )



# View Application Details Route 
@app.route("/application/details/<int:app_id>")
def application_details(app_id):
    if 'user_id' not in session:
        return redirect(url_for("login"))
    
    application = Application.query.get(app_id)
    if not application:
        return "<h1>Application not found</h1>"
    
    # Authorization check
    user_role = session.get('role')
    user_id = session.get('user_id')
    
    if user_role == 'student':
        user = User.query.get(user_id)
        if application.student.user_id != user_id:
            return "<h1>Unauthorized</h1>"
    elif user_role == 'company':
        user = User.query.get(user_id)
        company = user.company_profile
        if application.job.company_id != company.id:
            return "<h1>Unauthorized</h1>"
    elif user_role != 'admin':
        return "<h1>Unauthorized</h1>"
    
    return render_template(
        "application_details.html",
        application=application
    )


# --------------------------------------------------------------------------------------
# APP EXECUTION & DB INITIALIZATION


if __name__ == '__main__':
    with app.app_context():
        # Create all tables programmatically
        db.create_all()
        
        # Create admin user if not exists
        admin_user = User.query.filter_by(role="admin").first()
        if admin_user is None:
            admin_user = User(
                username="admin",
                email="admin@camphire.com",
                password="admin0",
                role="admin",
                profile_complete=True
            )
            db.session.add(admin_user)
            db.session.commit()
            print("Admin user created: username='admin', password='admin123'")
    
    app.run()