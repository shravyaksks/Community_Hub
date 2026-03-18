# IMPORT LIBRARIES

import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from flask_mail import Mail, Message

# ensure templates and static folders are correctly located regardless of working directory
app = Flask(__name__,
            template_folder=os.path.join(os.path.dirname(__file__), 'templates'),
            static_folder=os.path.join(os.path.dirname(__file__), 'static'))
app.secret_key = 'community_hub_final_fixed'

# DATABASE CONFIGURATION
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///community.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)




# EMAIL CONFIGURATION

app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'ksks2005shravya@gmail.com' 
app.config['MAIL_PASSWORD'] = 'tpjy awym lkvm xliz' 
app.config['MAIL_DEFAULT_SENDER'] = 'ksks2005shravya@gmail.com'

mail = Mail(app)

 
# DATABASE MODELS
 

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))
    role = db.Column(db.String(20)) 
    full_name = db.Column(db.String(100))

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    content = db.Column(db.Text)
    author = db.Column(db.String(100))
    date_posted = db.Column(db.DateTime, default=datetime.utcnow)

class MedicalRegistration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    camp_name = db.Column(db.String(200))
    patient_name = db.Column(db.String(100)) # New: Name of person attending
    age = db.Column(db.Integer)              # New: Age
    user_name = db.Column(db.String(100))    # Account owner
    date_created = db.Column(db.DateTime, default=datetime.utcnow)

class SportsRegistration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sport_name = db.Column(db.String(200))
    child_name = db.Column(db.String(100))   # New: Child's Name
    age = db.Column(db.Integer)              # New: Age
    user_name = db.Column(db.String(100))
    date_created = db.Column(db.DateTime, default=datetime.utcnow)

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    facility = db.Column(db.String(100))
    booking_date = db.Column(db.String(50))
    slot = db.Column(db.String(50))
    user_name = db.Column(db.String(100))


# EMAIL HELPER
def send_welcome_email(user_email, user_id, password):
    msg = Message("Welcome to MyCommunity Hub!", recipients=[user_email])
    msg.html = f"""
    <div style="font-family: Arial, sans-serif; border: 1px solid #ddd; padding: 20px; border-radius: 10px; max-width: 600px;">
        <h2 style="color: #2e7d32;">Welcome to the Community!</h2>
        <p>Hello <strong>{user_id}</strong>,</p>
        <p>Your resident account has been successfully created.</p>
        <div style="background-color: #f9f9f9; padding: 15px; border-radius: 5px; margin: 20px 0;">
            <p style="margin: 0;"><strong>User ID:</strong> {user_id}</p>
            <p style="margin: 0;"><strong>Password:</strong> {password}</p>
        </div>
        <a href="http://127.0.0.1:5000/login" style="background-color: #2e7d32; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; display: inline-block;">Login to Portal</a>
    </div>
    """
    mail.send(msg)


# ROUTES (THE PAGES)

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard' if session['role'] == 'admin' else 'newsfeed'))
    return redirect(url_for('home_page'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and user.password == request.form['password']:
            session['user_id'] = user.id
            session['role'] = user.role
            session['name'] = user.full_name
            # FIX: Ensure 'newsfeed' and 'dashboard' functions exist below
            target = 'dashboard' if user.role == 'admin' else 'newsfeed'
            return redirect(url_for(target))
        flash('Invalid Credentials', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/home')
def home_page():
    return render_template('home.html')

@app.route('/request_access', methods=['POST'])
def request_access():
    name = request.form.get('name')
    email = request.form.get('email')
    flat_no = request.form.get('flat_no')
    msg_body = request.form.get('message')

    try:
        msg = Message("NEW ACCESS REQUEST: Tenant Hub",
                      recipients=["ksks2005shravya@gmail.com"])
        msg.body = f"""
        New Access Request Received:
        ---------------------------
        Name: {name}
        Email: {email}
        Flat Number: {flat_no}
        Message: {msg_body}
        
        Please verify the tenant and add them to the database to generate their credentials.
        """
        mail.send(msg)
        flash('Request sent successfully! Management will contact you via email.', 'success')
    except Exception as e:
        flash(f'Error sending request: {str(e)}', 'error')
        
    return redirect(url_for('home_page'))

@app.route('/about-contact')
def about_page():
    return render_template('about.html')

@app.route('/services')
def services_page():
    return render_template('service.html')


@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('newsfeed'))
    
    if request.method == 'POST':
        name = request.form.get('renter_name')
        email = request.form.get('renter_email')
        pw = request.form.get('renter_password')
        
        # Prevent duplicate User IDs
        if User.query.filter_by(username=name).first():
            flash('User ID already exists!', 'error')
        else:
            new_renter = User(username=name, password=pw, role='tenant', full_name=name)
            db.session.add(new_renter)
            db.session.commit()
            
            try:
                send_welcome_email(email, name, pw)
                flash(f'User {name} added and Email sent!', 'success')
            except Exception as e:
                flash(f'User added, but Email failed: {str(e)}', 'error')
        return redirect(url_for('dashboard'))

    med_regs = MedicalRegistration.query.all()
    sport_regs = SportsRegistration.query.all()
    bookings = Booking.query.all()
    return render_template('dashboard.html', med_regs=med_regs, sport_regs=sport_regs, bookings=bookings)





@app.route('/newsfeed', methods=['GET', 'POST'])
def newsfeed():
    if 'user_id' not in session: return redirect(url_for('login'))
    if request.method == 'POST':
        db.session.add(Post(title=request.form['title'], content=request.form['content'], author=session['name']))
        db.session.commit()
        flash('Post Published!', 'success')
    posts = Post.query.order_by(Post.date_posted.desc()).all()
    return render_template('newsfeed.html', posts=posts)



@app.route('/delete_post/<int:post_id>')
def delete_post(post_id):
    if 'user_id' in session and session['role'] == 'admin':
        post = Post.query.get(post_id)
        if post:
            db.session.delete(post)
            db.session.commit()
            flash('Post deleted successfully!', 'success')
    return redirect(url_for('newsfeed'))

@app.route('/booking', methods=['GET', 'POST'])
def booking():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    s_date = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
    s_fac = request.args.get('facility', 'Community Hall')

    if request.method == 'POST':
        fac, date, slot = request.form.get('facility'), request.form.get('date'), request.form.get('slot')
        if Booking.query.filter_by(facility=fac, booking_date=date, slot=slot).first():
            flash('Slot already booked!', 'error')
        else:
            db.session.add(Booking(facility=fac, booking_date=date, slot=slot, user_name=session['name']))
            db.session.commit()
            flash('Booking Successful!', 'success')
            return redirect(url_for('booking', date=date, facility=fac))
            
    booked = Booking.query.filter_by(facility=s_fac, booking_date=s_date).all()
    booked_list = [b.slot for b in booked]
    return render_template('booking.html', booked_list=booked_list, selected_date=s_date, selected_facility=s_fac)

@app.route('/medical', methods=['GET', 'POST'])
def medical():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        patient_name = request.form.get('patient_name')
        age = request.form.get('age')
        camp = request.form.get('camp_name')

        # Validate required fields
        if not patient_name or not age:
            flash('Name and age are required!', 'error')
            return redirect(url_for('medical'))

        # Validate age is numeric
        try:
            age = int(age)
        except ValueError:
            flash('Age must be a number.', 'error')
            return redirect(url_for('medical'))

        # Prevent duplicate registrations
        exists = MedicalRegistration.query.filter_by(camp_name=camp, patient_name=patient_name).first()
        if exists:
            flash(f'{patient_name} is already registered for this camp!', 'error')
        else:
            db.session.add(MedicalRegistration(
                camp_name=camp,
                patient_name=patient_name,
                age=age,
                user_name=session['name']
            ))
            db.session.commit()
            flash('Registration Successful!', 'success')

    return render_template('medical.html')


@app.route('/sports', methods=['GET', 'POST'])
def sports():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        child_name = request.form.get('child_name')
        age = request.form.get('age')
        sport = request.form.get('sport_name')

        # Validate required fields
        if not child_name or not age:
            flash('Name and age are required!', 'error')
            return redirect(url_for('sports'))

        # Validate age is numeric
        try:
            age = int(age)
        except ValueError:
            flash('Age must be a number.', 'error')
            return redirect(url_for('sports'))

        # Validate age range
        if age < 5 or age > 18:
            flash('Age must be between 5 and 18 years for Sports!', 'error')
            return redirect(url_for('sports'))

        # Prevent duplicate registrations
        exists = SportsRegistration.query.filter_by(sport_name=sport, child_name=child_name).first()
        if exists:
            flash(f'{child_name} is already registered for this event!', 'error')
        else:
            db.session.add(SportsRegistration(
                sport_name=sport,
                child_name=child_name,
                age=age,
                user_name=session['name']
            ))
            db.session.commit()
            flash('Registration Successful!', 'success')

    return render_template('sports.html')


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        if not User.query.filter_by(username='admin').first():
            db.session.add(User(username='admin', password='password123', role='admin', full_name='Admin'))
            db.session.commit()
    app.run(debug=True)