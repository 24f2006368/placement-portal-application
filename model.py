# CampHire Placement portal Database
# MODEL - DATABASE REQUIRED FOR OUR PROJECT
# HERE WE ARE GOING TO CREATE 5 TABLES WHICH WILL BE NECCESSARY FOR THE FUNCTION
# OF OUR APPLICATION

#Basic imports for database
from extensions import db

#For date and time related stuff
from datetime import date


# ---------------------------------------------------------------------------
# USERS (admin / company / student)
# Here we distributed the users on the basis of roles WITHIN SAME TABLE


class User(db.Model):

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # admin / company / student as ROLES
    blocked = db.Column(db.Boolean, default=False)   # for blacklist feature
    
    # Status of profile completion
    profile_complete = db.Column(db.Boolean, default=False)
    
    # relationships with company_profile and student_profile

    company_profile = db.relationship(
        "CompanyProfile", back_populates="user", uselist=False)

    student_profile = db.relationship(
        "StudentProfile", back_populates="user", uselist = False)


# -------------------------------------------------------------------
# COMPANY PROFILE

#All details about the individual company 

class CompanyProfile(db.Model):

    __tablename__ = "company_profiles"

    id = db.Column(db.Integer, primary_key=True)

    #user id linked from User Table with foreign key

    user_id = db.Column(db.Integer,db.ForeignKey("users.id"), nullable=False,unique=True)
    website = db.Column(db.String(200))
    hr_contact = db.Column(db.String(120))
    about_company = db.Column(db.Text)
    approved = db.Column(db.Boolean, default=False) # status of company approval by admin

    # relationships
    user = db.relationship( "User", back_populates="company_profile" )

    job_posts = db.relationship( "JobPost",back_populates="company", cascade="all, delete")


# ---------------------------------------------------------------------------------------------------
# STUDENT PROFILE

#Basic data about students 

class StudentProfile(db.Model):

    __tablename__ = "student_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer,db.ForeignKey("users.id"),nullable=False, unique=True )  
    department = db.Column(db.String(120))
    skills = db.Column(db.String(300))
    cgpa = db.Column(db.Float)
    phone = db.Column(db.String(20))
    resume_file = db.Column(db.String(200))
    roll_no = db.Column(db.String(50), unique=True)
    graduation_year = db.Column(db.Integer)

    # relationships with main User table and applications table
    user = db.relationship("User",back_populates="student_profile")

    applications = db.relationship( "Application",back_populates="student", cascade="all, delete")


# -----------------------------------------------------------------------------------
# JOB POSTS (PLACEMENT DRIVES)


class JobPost(db.Model):

    __tablename__ = "job_posts"

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer,db.ForeignKey("company_profiles.id"), nullable=False)

    job_title = db.Column(db.String(150), nullable=False)
    job_desc = db.Column(db.Text)
    skills_required = db.Column(db.String(300))
    salary = db.Column(db.String(100))
    location = db.Column(db.String(100))
    deadline = db.Column(db.Date)
    approved = db.Column(db.Boolean, default=False)
    status = db.Column(db.String(20), default="open")

    # relationships with company profile and applications by students
    company = db.relationship("CompanyProfile",back_populates="job_posts" )

    applications = db.relationship("Application",back_populates="job", cascade="all, delete")


# ------------------------------------------------------------------------------------------------
# APPLICATIONS


class Application(db.Model):

    __tablename__ = "applications"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer,db.ForeignKey("student_profiles.id"),nullable=False)
    job_id = db.Column(db.Integer,db.ForeignKey("job_posts.id"),nullable=False)
    applied_on = db.Column(db.Date, default=date.today) #application date

    #Status (Applied / Shortlisted / Selected / Rejected)
    status = db.Column(db.String(30), default="applied")

    # relationships 
    #Each application is linked to one student
    student = db.relationship(
        "StudentProfile",
        back_populates="applications")
    
    #Each application is linked to one job post
    job = db.relationship(
        "JobPost",
        back_populates="applications")

    # this one prevents duplicate applications
    __table_args__ = (
        db.UniqueConstraint("student_id", "job_id", name="unique_application"),)