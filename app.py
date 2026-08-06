import pickle, joblib
import numpy as np
import sqlite3
import re
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

# =======================
# Load Models & Scalers
# =======================
scaler_crop = joblib.load('models/scaler_crop.pkl')
model_crop = joblib.load('models/model_crop.sav')

scaler_yield = joblib.load('models/scaler_yield.pkl')
model_yield = joblib.load('models/model_yield.sav')

scaler_survival = joblib.load('models/scaler_survival.pkl')
model_survival = joblib.load('models/model_survival.sav')

# =======================
# Manual Crop Label Mapping
# =======================
crop_labels = {
    0: 'Arecanut',
    1: 'Banana',
    2: 'Maize',
    3: 'Paddy',
    4: 'Sugarcane',
    5: 'Wheat'
}

# =======================
# Routes


@app.route('/predict', methods=['POST'])
def predict():
    try:
        # Collect form inputs
        feature_names = [
            'PH', 'EC', 'Organic_Carbon', 'Available_N', 'Available_P',
            'Available_K', 'Available_S', 'Available_Zn', 'Available_B',
            'Available_Fe', 'Available_Mn', 'Available_Cu'
        ]
        features = [float(request.form.get(f)) for f in feature_names]
        features_array = np.array(features).reshape(1, -1)

        # Crop Prediction
        crop_scaled = scaler_crop.transform(features_array)
        crop_pred = int(model_crop.predict(crop_scaled)[0])
        crop_name = crop_labels.get(crop_pred, "Unknown Crop")

        # Yield Prediction (append crop code)
        crop_code = np.array([[crop_pred]])
        yield_input = np.concatenate([features_array, crop_code], axis=1)
        yield_scaled = scaler_yield.transform(yield_input)
        yield_pred = float(model_yield.predict(yield_scaled)[0])

        # Survival Rate Prediction (append yield)
        survival_input = np.concatenate([features_array, crop_code], axis=1)
        survival_scaled = scaler_survival.transform(survival_input)
        survival_pred = float(model_survival.predict(survival_scaled)[0])

        print(crop_name, yield_pred, survival_pred)

        return render_template(
            'results.html',
            crop=crop_name,
            yield_pred=round(yield_pred, 2),
            survival_rate=round(survival_pred, 2)
        )

    except Exception as e:
        return render_template('predict.html', error=f"Error: {str(e)}")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "GET":
        return render_template("signup.html")
    else:
        username = request.form.get('user','')
        name = request.form.get('name','')
        email = request.form.get('email','')
        number = request.form.get('mobile','')
        password = request.form.get('password','')

        # Server-side validation
        username_pattern = r'^.{6,}$'
        name_pattern = r'^[A-Za-z ]{3,}$'
        email_pattern = r'^[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}$'
        mobile_pattern = r'^[6-9][0-9]{9}$'
        password_pattern = r'^(?=.*\d)(?=.*[a-z])(?=.*[A-Z]).{8,}$'

        if not re.match(username_pattern, username):
            return render_template("signup.html", message="Username must be at least 6 characters.")
        if not re.match(name_pattern, name):
            return render_template("signup.html", message="Full Name must be at least 3 letters, only letters and spaces allowed.")
        if not re.match(email_pattern, email):
            return render_template("signup.html", message="Enter a valid email address.")
        if not re.match(mobile_pattern, number):
            return render_template("signup.html", message="Mobile must start with 6-9 and be 10 digits.")
        if not re.match(password_pattern, password):
            return render_template("signup.html", message="Password must be at least 8 characters, with an uppercase letter, a number, and a lowercase letter.")

        con = sqlite3.connect('signup.db')
        cur = con.cursor()
        cur.execute("SELECT 1 FROM info WHERE user = ?", (username,))
        if cur.fetchone():
            con.close()
            return render_template("signup.html", message="Username already exists. Please choose another.")
        
        cur.execute("insert into `info` (`user`,`name`, `email`,`mobile`,`password`) VALUES (?, ?, ?, ?, ?)",(username,name,email,number,password))
        con.commit()
        con.close()
        return redirect(url_for('login'))

@app.route("/signin", methods=["GET", "POST"])
def signin():
    if request.method == "GET":
        return render_template("signin.html")
    else:
        mail1 = request.form.get('user','')
        password1 = request.form.get('password','')
        con = sqlite3.connect('signup.db')
        cur = con.cursor()
        cur.execute("select `user`, `password` from info where `user` = ? AND `password` = ?",(mail1,password1,))
        data = cur.fetchone()

        if data == None:
            return render_template("signin.html", message="Invalid username or password.")    

        elif mail1 == 'admin' and password1 == 'admin':
            return render_template("home.html", message=f"Welcome {mail1}")

        elif mail1 == str(data[0]) and password1 == str(data[1]):
            return render_template("home.html", message=f"Welcome {mail1}")
        else:
            return render_template("signin.html", message="Invalid username or password.")

@app.route('/')
def index():
	return render_template('index.html')

@app.route('/home')
def home():
	return render_template('home.html')

@app.route('/prediction')
def prediction():
	return render_template('predict.html')

@app.route('/graph1')
def graph1():
	return render_template('graph1.html')

@app.route('/graph2')
def graph2():
	return render_template('graph2.html')

@app.route('/graph3')
def graph3():
	return render_template('graph3.html')

@app.route('/logon')
def logon():
	return render_template('signup.html')

@app.route('/login')
def login():
	return render_template('signin.html')


if __name__ == "__main__":
    app.run(debug=False)
