
from flask import Blueprint, redirect, url_for, session, request, render_template, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from authlib.integrations.flask_client import OAuth
from app import db, login_manager
import os

auth = Blueprint('auth', __name__)
oauth = OAuth()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    name = db.Column(db.String(150))
    profile_pic = db.Column(db.String(250), default="")
    password = db.Column(db.String(200), nullable=True)

@auth.record_once
def on_load(state):
    oauth.init_app(state.app)
    oauth.register(
        name='google',
        client_id='1000128242601-r5as97un3s37u40sic6so4trbujr1db3.apps.googleusercontent.com',
        client_secret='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',
        server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
        api_base_url='https://openidconnect.googleapis.com/v1/',
        client_kwargs={'scope': 'openid email profile'},
    )

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@auth.route('/login')
def login():
    return render_template('login.html')

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        name = request.form['name']
        password = generate_password_hash(request.form['password'], method='pbkdf2:sha256')
        if User.query.filter_by(email=email).first():
            flash("Email already exists.")
            return redirect(url_for('auth.login'))

        new_user = User(email=email, name=name, password=password)
        db.session.add(new_user)
        db.session.commit()
        login_user(new_user)
        return redirect(url_for('main.index'))

    return render_template('register.html')

@auth.route('/manual_login', methods=['POST'])
def manual_login():
    email = request.form['email']
    password = request.form['password']
    user = User.query.filter_by(email=email).first()
    if user and user.password and check_password_hash(user.password, password):
        login_user(user)
        return redirect(url_for('main.index'))
    flash("Invalid credentials.")
    return redirect(url_for('auth.login'))

@auth.route('/login/google')
def login_google():
    redirect_uri = url_for('auth.authorize', _external=True)
    return oauth.google.authorize_redirect(redirect_uri)

@auth.route('/authorize')
def authorize():
    token = oauth.google.authorize_access_token()
    user_info = oauth.google.get('userinfo').json()
    user = User.query.filter_by(email=user_info['email']).first()

    if not user:
        user = User(email=user_info['email'], name=user_info['name'], profile_pic=user_info.get('picture'))
        db.session.add(user)
        db.session.commit()

    login_user(user)
    return redirect(url_for('main.index'))

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.index'))
