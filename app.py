# CAMPHIRE PLACEMENT PORTAL APP -

#All the imports needed for the working of app

from flask import Flask, render_template, redirect, request, session, url_for
from extensions import db
from model import *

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
    # companies waiting for approval
    pending_companies = CompanyProfile.query.filter_by(approved=False).all()
    return render_template(
        "admin_dashboard.html",
        companies=pending_companies
    )

@app.route("/admin/approve/<int:id>")
def approve_company(id):

    if session.get("role") != "admin":
        return redirect(url_for("login"))
    company = CompanyProfile.query.get(id)
    if company:
        company.approved = True
        db.session.commit()
    return redirect(url_for("admin_dashboard"))

@app.route("/company/dashboard/<int:id>")
def company_dashboard(id):
    if 'user_id' not in session or session.get('user_id') != id:
        return redirect(url_for("login"))
    return redirect(url_for("company_dashboard"))

@app.route("/student/dashboard/<int:id>")
def student_dashboard(id):
    if 'user_id' not in session or session.get('user_id') != id:
        return redirect(url_for("login"))
    return redirect(url_for("student_dashboard"))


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
                password="admin123",
                role="admin",
                profile_complete=True
            )
            db.session.add(admin_user)
            db.session.commit()
            print("Admin user created: username='admin', password='admin123'")
    
    app.run()