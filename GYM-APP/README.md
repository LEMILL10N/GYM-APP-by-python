# 🏋️ Gym Management System

A modern, secure, and user-friendly gym management system built with Flask.

## ✨ Features

### 🔐 Security
- **Password Hashing**: Secure password storage using Werkzeug
- **Input Validation**: Comprehensive form validation and sanitization
- **Error Handling**: Proper error handling throughout the application
- **Session Management**: Secure login/logout functionality

### 👥 Member Management
- Add new members with detailed information
- Email and phone number validation
- Membership type categorization (Basic, Premium, VIP, Student, Senior)
- Membership status tracking (Active/Expired)
- Soft delete functionality

### 🕒 Attendance Tracking
- Member check-in/check-out system
- Duration calculation
- Date and time tracking
- Member dropdown selection

### 💳 Payment Management
- Payment record creation
- Multiple payment methods support
- Payment status tracking (Paid, Pending, Overdue)
- Notes and additional information
- Amount validation

### 🎨 Modern UI/UX
- **Responsive Design**: Works on desktop, tablet, and mobile
- **Modern Styling**: Beautiful gradient backgrounds and glassmorphism effects
- **Flash Messages**: User feedback for all actions
- **Interactive Elements**: Hover effects and smooth transitions
- **Status Badges**: Visual indicators for membership types and payment status

## 🚀 Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd GYM-APP
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**
   ```bash
   python app.py
   ```

4. **Access the application**
   - Open your browser and go to `http://localhost:5000`
   - Default login credentials:
     - Username: `admin`
     - Password: `1234`

## 🗄️ Database

The application uses SQLite database with the following models:

- **Admin**: User authentication
- **Member**: Member information and membership details
- **Attendance**: Check-in/check-out records
- **Payment**: Payment transactions

## 🔧 Technical Improvements

### Backend
- ✅ Fixed deprecated `@app.before_first_request` decorator
- ✅ Implemented proper database relationships with foreign keys
- ✅ Added comprehensive input validation
- ✅ Implemented secure password hashing
- ✅ Added proper error handling and rollback mechanisms
- ✅ Used proper date/time handling

### Frontend
- ✅ Modern, responsive CSS with glassmorphism design
- ✅ Flash message system for user feedback
- ✅ Member dropdown selection in forms
- ✅ Status badges and visual indicators
- ✅ Mobile-friendly responsive design
- ✅ Interactive hover effects and animations

### Security
- ✅ Password hashing with Werkzeug
- ✅ Input sanitization and validation
- ✅ Proper error handling
- ✅ Session management

## 📱 Responsive Design

The application is fully responsive and works seamlessly on:
- Desktop computers
- Tablets
- Mobile phones

## 🎯 Usage

1. **Login**: Use the admin credentials to access the system
2. **Dashboard**: View overview statistics and navigate to different sections
3. **Members**: Add, view, and manage gym members
4. **Attendance**: Track member check-ins and check-outs
5. **Payments**: Record and manage payment transactions

## 🔮 Future Enhancements

- [ ] Edit functionality for members, attendance, and payments
- [ ] Member photo upload
- [ ] Advanced reporting and analytics
- [ ] Email notifications
- [ ] Member self-service portal
- [ ] Equipment management
- [ ] Class scheduling
- [ ] Staff management

## 🛠️ Technologies Used

- **Backend**: Flask, SQLAlchemy, Flask-Login
- **Frontend**: HTML5, CSS3, JavaScript
- **Database**: SQLite
- **Security**: Werkzeug password hashing

## 📄 License

This project is open source and available under the MIT License.
