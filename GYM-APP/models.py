from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date

db = SQLAlchemy()

class Admin(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Member(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(50))
    email = db.Column(db.String(100))
    membership_type = db.Column(db.String(50), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_payment_date = db.Column(db.Date)
    total_payments = db.Column(db.Integer, default=0)
    total_amount_paid = db.Column(db.Float, default=0.0)
    
    # Relationships
    attendance_records = db.relationship('Attendance', backref='member', lazy=True, cascade='all, delete-orphan')
    payments = db.relationship('Payment', backref='member', lazy=True, cascade='all, delete-orphan')
    
    def get_membership_status(self):
        """Get current membership status"""
        today = date.today()
        if self.end_date >= today:
            return "Active"
        else:
            return "Expired"
    
    def extend_membership(self, months=1):
        """Extend membership by specified months"""
        if self.end_date >= date.today():
            # If still active, extend from current end date
            new_end_date = self.end_date
        else:
            # If expired, extend from today
            new_end_date = date.today()
        
        # Add months to end date
        year = new_end_date.year
        month = new_end_date.month + months
        day = new_end_date.day
        
        # Handle year overflow
        while month > 12:
            month -= 12
            year += 1
        
        # Handle day overflow (e.g., Jan 31 + 1 month = Feb 28/29)
        try:
            new_end_date = date(year, month, day)
        except ValueError:
            # If day doesn't exist in target month, use last day of month
            import calendar
            last_day = calendar.monthrange(year, month)[1]
            new_end_date = date(year, month, min(day, last_day))
        
        self.end_date = new_end_date
        self.is_active = True
        return new_end_date

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    check_in = db.Column(db.DateTime, nullable=False)
    check_out = db.Column(db.DateTime)
    date = db.Column(db.Date, nullable=False, default=datetime.utcnow().date)
    
    def __repr__(self):
        return f'<Attendance {self.member.name} - {self.date}>'

class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    payment_date = db.Column(db.Date, nullable=False, default=datetime.utcnow().date)
    status = db.Column(db.String(20), nullable=False, default='Pending')
    payment_method = db.Column(db.String(50))
    notes = db.Column(db.Text)
    membership_extension_months = db.Column(db.Integer, default=1)
    new_end_date = db.Column(db.Date)
    
    def __repr__(self):
        return f'<Payment {self.member.name} - ${self.amount}>'
    
    def process_payment(self):
        """Process payment and extend membership"""
        try:
            if not self.member_id:
                raise ValueError("No member_id provided for payment")
                
            if not self.amount or self.amount <= 0:
                raise ValueError("Invalid payment amount")
                
            if not self.membership_extension_months or self.membership_extension_months <= 0:
                raise ValueError("Invalid extension months")
                
            if self.status == 'Paid':
                if not self.member:
                    raise ValueError(f"Member not found for payment (member_id: {self.member_id})")
                
                # Extend membership
                new_end_date = self.member.extend_membership(self.membership_extension_months)
                self.new_end_date = new_end_date
                
                # Update member payment statistics
                self.member.last_payment_date = self.payment_date
                self.member.total_payments += 1
                self.member.total_amount_paid += self.amount
                self.member.is_active = True
                
                print(f"Payment processed successfully: Member={self.member.name}, Amount={self.amount}, NewEndDate={new_end_date}")
                return new_end_date
            return None
        except Exception as e:
            error_msg = f"Payment processing error: {str(e)}"
            print(error_msg)
            db.session.rollback()
            raise ValueError(error_msg)
