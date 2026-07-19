from flask import Flask, render_template, redirect, url_for, request, flash, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from datetime import datetime, date
from models import db, Admin, Member, Attendance, Payment
import re
import pandas as pd
from io import BytesIO

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SECRET_KEY'] = 'gym-secret-key'
db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Admin, int(user_id))


def create_tables():
    with app.app_context():
        db.create_all()
        if not Admin.query.first():
            admin = Admin(username="admin")
            admin.set_password("1234")
            db.session.add(admin)
            db.session.commit()


# LOGIN
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        if not username or not password:
            flash('Please fill in all fields', 'error')
            return render_template('login.html')
        
        user = Admin.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password', 'error')
            return render_template('login.html')
    return render_template('login.html')


# DASHBOARD
@app.route('/dashboard')
@login_required
def dashboard():
    # Get active members count
    total_members = Member.query.filter_by(is_active=True).count()
    
    # Get payments stats
    total_payments = Payment.query.filter_by(status='Paid').count()
    total_amount = db.session.query(db.func.sum(Payment.amount)).filter_by(status='Paid').scalar() or 0
    
    # Get today's attendance
    today = date.today()
    today_attendance = Attendance.query.filter_by(date=today).count()
    active_now = Attendance.query.filter_by(date=today).filter(Attendance.check_out.is_(None)).count()
    
    return render_template('dashboard.html',
                         total_members=total_members,
                         total_payments=total_payments,
                         total_amount=total_amount,
                         today_attendance=today_attendance,
                         active_now=active_now)


# MEMBERS
@app.route('/members', methods=['GET', 'POST'])
@login_required
def members():
    if request.method == 'POST':
        try:
            name = request.form.get('name', '').strip()
            phone = request.form.get('phone', '').strip()
            email = request.form.get('email', '').strip()
            mtype = request.form.get('membership_type', '').strip()
            start_date_str = request.form.get('start_date', '')
            end_date_str = request.form.get('end_date', '')
            
            # Validation
            if not name or not mtype or not start_date_str or not end_date_str:
                flash('Please fill in all required fields', 'error')
                return redirect(url_for('members'))
            
            # Convert date strings to date objects
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            
            if start_date >= end_date:
                flash('End date must be after start date', 'error')
                return redirect(url_for('members'))
            
            # Email validation
            if email and not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
                flash('Please enter a valid email address', 'error')
                return redirect(url_for('members'))
            
            new_member = Member(
                name=name, 
                phone=phone, 
                email=email,
                membership_type=mtype, 
                start_date=start_date, 
                end_date=end_date
            )
            db.session.add(new_member)
            db.session.commit()
            flash('Member added successfully!', 'success')
            return redirect(url_for('members'))
            
        except ValueError:
            flash('Invalid date format', 'error')
            return redirect(url_for('members'))
        except Exception as e:
            db.session.rollback()
            flash('Error adding member. Please try again.', 'error')
            return redirect(url_for('members'))
    
    members = Member.query.filter_by(is_active=True).order_by(Member.name).all()
    return render_template('members.html', members=members, current_date=date.today())


@app.route('/delete_member/<int:id>')
@login_required
def delete_member(id):
    try:
        member = db.session.get(Member, id)
        if not member:
            flash('Member not found', 'error')
            return redirect(url_for('members'))
        member.is_active = False  # Soft delete
        db.session.commit()
        flash('Member deactivated successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error deleting member', 'error')
    return redirect(url_for('members'))


# EDIT MEMBER
@app.route('/edit_member/<int:id>', methods=['POST'])
@login_required
def edit_member(id):
    try:
        member = db.session.get(Member, id)
        if not member:
            return jsonify({'error': 'Member not found'}), 404

        data = request.json
        member.name = data.get('name', member.name).strip()
        member.email = data.get('email', member.email)
        member.phone = data.get('phone', member.phone)
        member.membership_type = data.get('membership_type', member.membership_type)
        
        # Convert date strings to date objects
        if 'start_date' in data:
            member.start_date = datetime.strptime(data['start_date'], '%Y-%m-%d').date()
        if 'end_date' in data:
            member.end_date = datetime.strptime(data['end_date'], '%Y-%m-%d').date()

        if member.start_date >= member.end_date:
            return jsonify({'error': 'End date must be after start date'}), 400

        db.session.commit()
        return jsonify({
            'message': 'Member updated successfully',
            'member': {
                'name': member.name,
                'email': member.email,
                'phone': member.phone,
                'membership_type': member.membership_type,
                'start_date': member.start_date.strftime('%Y-%m-%d'),
                'end_date': member.end_date.strftime('%Y-%m-%d')
            }
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ATTENDANCE
@app.route('/attendance')
@login_required
def attendance():
    from datetime import timedelta
    
    attendance_records = Attendance.query.join(Member).filter(Member.is_active == True).order_by(Attendance.date.desc(), Attendance.check_in.desc()).all()
    members = Member.query.filter_by(is_active=True).order_by(Member.name).all()
    
    # Calculate dates for expiry alerts
    today = date.today()
    three_days_later = today + timedelta(days=3)
    
    return render_template('attendance.html', 
                         attendance=attendance_records, 
                         members=members,
                         today=today,
                         three_days_later=three_days_later)

# CHECK-IN
@app.route('/check_in', methods=['POST'])
@login_required
def check_in():
    try:
        member_id = request.form.get('member_id')
        
        if not member_id:
            flash('Please select a member to check in', 'error')
            return redirect(url_for('attendance'))
        
        member = db.session.get(Member, member_id)
        if not member:
            flash('Member not found', 'error')
            return redirect(url_for('attendance'))
        
        # Check if member is already checked in (no check-out time)
        existing_checkin = Attendance.query.filter_by(
            member_id=member_id, 
            date=date.today()
        ).filter(Attendance.check_out.is_(None)).first()
        
        if existing_checkin:
            flash(f'{member.name} is already checked in today!', 'error')
            return redirect(url_for('attendance'))
        
        # Create check-in record
        check_in_time = datetime.now()
        record = Attendance(
            member_id=member_id,
            check_in=check_in_time,
            check_out=None,
            date=check_in_time.date()
        )
        db.session.add(record)
        db.session.commit()
        flash(f'{member.name} checked in successfully at {check_in_time.strftime("%H:%M")}!', 'success')
        return redirect(url_for('attendance'))
        
    except Exception as e:
        db.session.rollback()
        flash('Error checking in member', 'error')
        return redirect(url_for('attendance'))

# CHECK-OUT
@app.route('/check_out', methods=['POST'])
@login_required
def check_out():
    try:
        member_id = request.form.get('member_id')
        
        if not member_id:
            flash('Please select a member to check out', 'error')
            return redirect(url_for('attendance'))
        
        member = db.session.get(Member, member_id)
        if not member:
            flash('Member not found', 'error')
            return redirect(url_for('attendance'))
        
        # Find today's check-in record without check-out
        existing_checkin = Attendance.query.filter_by(
            member_id=member_id, 
            date=date.today()
        ).filter(Attendance.check_out.is_(None)).first()
        
        if not existing_checkin:
            flash(f'{member.name} is not checked in today!', 'error')
            return redirect(url_for('attendance'))
        
        # Update with check-out time
        check_out_time = datetime.now()
        existing_checkin.check_out = check_out_time
        db.session.commit()
        
        # Calculate duration
        duration = check_out_time - existing_checkin.check_in
        hours = duration.seconds // 3600
        minutes = (duration.seconds % 3600) // 60
        
        flash(f'{member.name} checked out successfully at {check_out_time.strftime("%H:%M")}! Duration: {hours}h {minutes}m', 'success')
        return redirect(url_for('attendance'))
        
    except Exception as e:
        db.session.rollback()
        flash('Error checking out member', 'error')
        return redirect(url_for('attendance'))


@app.route('/delete_attendance/<int:id>')
@login_required
def delete_attendance(id):
    try:
        record = db.session.get(Attendance, id)
        if not record:
            flash('Attendance record not found', 'error')
            return redirect(url_for('attendance'))
        db.session.delete(record)
        db.session.commit()
        flash('Attendance record deleted successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error deleting attendance record', 'error')
    return redirect(url_for('attendance'))


# PAYMENTS
@app.route('/payments', methods=['GET', 'POST'])
@login_required
def payments():
    if request.method == 'POST':
        try:
            # Validate required fields
            member_id = request.form.get('member_id')
            amount_str = request.form.get('amount')
            is_first_payment = request.form.get('is_first_payment') == 'true'
            status = 'Pending'
            
            if not all([member_id, amount_str]):
                raise ValueError("Missing required fields")
            
            # Validate member exists
            member = db.session.get(Member, member_id)
            if not member:
                raise ValueError(f"Member not found with ID: {member_id}")
            
            # Validate amount
            try:
                amount = float(amount_str)
                if amount <= 0:
                    raise ValueError("Amount must be greater than 0")
            except ValueError:
                raise ValueError("Invalid amount format")
            
            # Get other fields
            payment_method = request.form.get('payment_method', '')
            notes = request.form.get('notes', '')
            payment_date_str = request.form.get('payment_date', '')
            extension_months_str = request.form.get('extension_months', '1')
            
            # Validate extension months
            try:
                extension_months = int(extension_months_str)
                if extension_months < 0:
                    raise ValueError("Extension months cannot be negative")
            except ValueError:
                raise ValueError("Invalid extension months format")
            
            # Parse payment date
            payment_date = None
            try:
                if payment_date_str:
                    payment_date = datetime.strptime(payment_date_str, '%Y-%m-%d').date()
                else:
                    payment_date = date.today()
            except ValueError:
                raise ValueError("Invalid payment date format")
            
            # Create and save payment
            payment = Payment(
                member_id=member_id,
                amount=amount,
                payment_date=payment_date,
                status=status,
                payment_method=payment_method,
                notes=notes,
                membership_extension_months=extension_months if not is_first_payment else 0
            )
            
            db.session.add(payment)
            db.session.flush()
            
            if status == 'Paid':
                if is_first_payment:
                    # First payment - don't extend, just record
                    payment.new_end_date = member.end_date
                    member.last_payment_date = payment_date
                    member.total_payments += 1
                    member.total_amount_paid += amount
                    db.session.commit()
                    flash(f'First payment recorded for {member.name}! No date extension (already set).', 'success')
                else:
                    # Regular payment - extend membership
                    new_end_date = payment.process_payment()
                    if new_end_date:
                        db.session.commit()
                        flash(f'Payment processed! {member.name}\'s membership extended to {new_end_date.strftime("%Y-%m-%d")}', 'success')
                    else:
                        raise ValueError("Payment processed but membership extension failed")
            else:
                db.session.commit()
                flash('Payment recorded. You can process it from the Payments list', 'info')
            
            return redirect(url_for('payments'))
            
        except ValueError as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'error')
            print(f"Payment error: {str(e)}")
            return redirect(url_for('payments'))
        except Exception as e:
            db.session.rollback()
            flash('An unexpected error occurred while processing payment', 'error')
            print(f"Unexpected payment error: {str(e)}")
            return redirect(url_for('payments'))
    
    payments = Payment.query.join(Member).filter(Member.is_active == True).order_by(Payment.payment_date.desc()).all()
    members = Member.query.filter_by(is_active=True).order_by(Member.name).all()
    return render_template('payments.html', payments=payments, members=members)


@app.route('/process_payment/<int:id>')
@login_required
def process_payment(id):
    try:
        payment = db.session.get(Payment, id)
        if not payment:
            flash('Payment record not found', 'error')
            return redirect(url_for('payments'))
        
        if payment.status != 'Paid':
            payment.status = 'Paid'
            
            # Check if this is first payment (no extension)
            if payment.membership_extension_months == 0:
                # First payment - don't extend
                payment.new_end_date = payment.member.end_date
                payment.member.last_payment_date = payment.payment_date
                payment.member.total_payments += 1
                payment.member.total_amount_paid += payment.amount
                flash(f'First payment processed for {payment.member.name}! No date extension.', 'success')
            else:
                # Regular payment - extend membership
                new_end_date = payment.process_payment()
                if new_end_date:
                    flash(f'Payment processed! {payment.member.name}\'s membership extended to {new_end_date.strftime("%Y-%m-%d")}', 'success')
                else:
                    flash('Payment status updated but could not extend membership', 'warning')
        else:
            flash('Payment is already processed', 'info')
        
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash('Error processing payment', 'error')
        print(f"Process payment error: {str(e)}")
    return redirect(url_for('payments'))

@app.route('/delete_payment/<int:id>')
@login_required
def delete_payment(id):
    try:
        payment = db.session.get(Payment, id)
        if not payment:
            flash('Payment record not found', 'error')
            return redirect(url_for('payments'))
        db.session.delete(payment)
        db.session.commit()
        flash('Payment record deleted successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error deleting payment record', 'error')
    return redirect(url_for('payments'))


@app.route('/export_members')
@login_required
def export_members():
    members = Member.query.filter_by(is_active=True).all()
    data = [[
        m.name, m.email, m.phone, m.membership_type,
        m.start_date.strftime('%Y-%m-%d'),
        m.end_date.strftime('%Y-%m-%d'),
        m.get_membership_status()
    ] for m in members]
    
    columns = ['Name', 'Email', 'Phone', 'Membership Type', 'Start Date', 'End Date', 'Status']
    output = export_to_excel(data, columns, 'Members')
    
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'members_export_{datetime.now().strftime("%Y%m%d")}.xlsx'
    )

@app.route('/export_attendance')
@login_required
def export_attendance():
    records = Attendance.query.join(Member).filter(Member.is_active == True).all()
    data = [[
        r.member.name,
        r.date.strftime('%Y-%m-%d'),
        r.check_in.strftime('%H:%M'),
        r.check_out.strftime('%H:%M') if r.check_out else 'Still in gym',
        f"{(r.check_out - r.check_in).seconds//3600}h {((r.check_out - r.check_in).seconds//60)%60}m" if r.check_out else '-'
    ] for r in records]
    
    columns = ['Member', 'Date', 'Check In', 'Check Out', 'Duration']
    output = export_to_excel(data, columns, 'Attendance')
    
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'attendance_export_{datetime.now().strftime("%Y%m%d")}.xlsx'
    )

@app.route('/export_payments')
@login_required
def export_payments():
    payments = Payment.query.join(Member).filter(Member.is_active == True).all()
    data = [[
        p.member.name,
        f"{p.amount:.2f} MAD",
        p.payment_date.strftime('%Y-%m-%d'),
        p.payment_method or 'N/A',
        p.notes or 'N/A',
        p.membership_extension_months,
        p.new_end_date.strftime('%Y-%m-%d') if p.new_end_date else 'Not processed'
    ] for p in payments]
    
    columns = ['Member', 'Amount', 'Date', 'Method', 'Notes', 'Extension Months', 'New End Date']
    output = export_to_excel(data, columns, 'Payments')
    
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'payments_export_{datetime.now().strftime("%Y%m%d")}.xlsx'
    )

def export_to_excel(data, columns, sheet_name):
    output = BytesIO()
    df = pd.DataFrame(data, columns=columns)
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name=sheet_name, index=False)
    output.seek(0)
    return output

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


if __name__ == "__main__":
    create_tables()
    app.run(debug=True)