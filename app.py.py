from flask import Flask, render_template, request, session, redirect
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
from datetime import datetime
from flask_mail import Mail
import json
import math
import os


with open('configs.json','r') as json_file:
    params = json.load(json_file)["params"]

local_server = True
app = Flask(__name__)
app.secret_key = 'super secret-key'
app.config['UPLOAD_FOLDER'] = params['upload_location']
app.config.update(
    MAIL_SERVER='smtp.gmail.com',
    MAIL_PORT=465,
    MAIL_USE_SSL=True,
    MAIL_USERNAME=params['gmail-user'],
    MAIL_PASSWORD=params['gmail-password']

)
mail = Mail(app)
if local_server:
    app.config['SQLALCHEMY_DATABASE_URI'] = params['local_uri']
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = params['prod_uri']

db = SQLAlchemy(app)


class Contacts(db.Model):

    sno = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    phone_num = db.Column(db.String(12), nullable=False)
    msg = db.Column(db.String(120), nullable=False)
    date = db.Column(db.DateTime, nullable=True)
    email = db.Column(db.String(120), nullable=False)

class Posts(db.Model):

    sno = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(80), nullable=False)
    slug = db.Column(db.String(25), nullable=False)
    content = db.Column(db.String(120), nullable=False)
    date = db.Column(db.DateTime, nullable=True)
    img_file = db.Column(db.String(20), nullable=True)
    tag_line = db.Column(db.String(50), nullable=False)


@app.route("/")
def home():
    posts = Posts.query.filter_by().all()
    last = math.ceil(len(posts)/int(params['no_of_posts']))
    #[0:params['no_of_posts']]

    page = (request.args.get('page'))
    if (not str(page).isdigit()):
        page = 1
    page = int(page)
    posts = posts[(page - 1)*int(params['no_of_posts']): (page-1)*int(params['no_of_posts'])+ int(params['no_of_posts'])]


    #no_of_posts = int(params['no_of_posts'])
    #posts = posts[page * no_of_posts: (page + 1) * no_of_posts]

    if page==1:
        previous = '#'
        next = "/?page="+ str(page+1)

    elif (page==last):
        previous = "/?page=" + str(page - 1)
        next = "#"

    else:
        previous = "/?page=" + str(page - 1)
        next = "/?page=" + str(page + 1)




    return render_template('index.html', params =params, posts=posts, prev = previous, next = next)


@app.route("/about")
def about():
    return render_template('about.html', params =params)


@app.route("/signin", methods=['GET', 'POST'])
def signin():

    if 'user' in session and session['user'] == params['admin_user']:
        posts = Posts.query.all()
        return render_template('dashboard.html', params = params, posts = posts)


    if request.method=='POST':
        username = request.form.get('email')
        userpass = request.form.get('password')
        if (username == params['admin_user'] and userpass == params['admin_password']):
            session['user'] = username
            posts = Posts.query.all()
            return render_template('dashboard.html',params = params, posts=posts)

    return render_template('signin.html', params =params)

@app.route("/post/<string:post_slug>", methods=['GET'])
def post_route(post_slug):
    post = Posts.query.filter_by(slug=post_slug).first()

    return render_template('post.html', params =params,  post=post)


@app.route("/edit/<string:sno>", methods = ['GET', 'POST'])
def edit(sno):
    if ('user' in session and session['user'] == params['admin_user']):
        if request.method == 'POST':
            box_title = request.form.get('title')
            tline = request.form.get('tline')
            slug = request.form.get('slug')
            content = request.form.get('content')
            img_file = request.form.get('img_file')

            if sno=='0':
                post = Posts(title=box_title,slug=slug,content=content,tag_line=tline,img_file=img_file,date= datetime.now())
                db.session.add(post)
                db.session.commit()
                return  redirect('/signin')

            else:
                post = Posts.query.filter_by(sno=sno).first()
                post.title = box_title
                post.slug = slug
                post.content = content
                post.tag_line = tline
                post.img_file = img_file
                db.session.commit()
                return redirect('/edit/' + sno)

        post = Posts.query.filter_by(sno=sno).first()
        return render_template('edit.html', params=params, post=post, sno=sno)

    return redirect('/signin')

@app.route("/uploader", methods = ['GET', 'POST'])
def uploader():
    if ('user' in session and session['user'] == params['admin_user']):
        if (request.method == 'POST'):
            f = request.files['file1']
            f.save(os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(f.filename)))
            return "Uploaded successfully"

@app.route("/logout", methods = ['GET', 'POST'])
def logout():
    session.pop('user', None)
    return redirect('/signin')

@app.route("/delete/<string:sno>", methods = ['GET', 'POST'])
def delete(sno):
    if ('user' in session and session['user'] == params['admin_user']):
        post = Posts.query.filter_by(sno=sno).first()
        db.session.delete(post)
        db.session.commit()
        return redirect('/signin')
    return redirect('/signin')

@app.route("/contact", methods = ['GET', 'POST'])
def contact():
    if request.method=='POST':
        '''Add entry to the database'''
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone_num')
        message = request.form.get('msg')
        entry = Contacts(name=name, phone_num = phone, msg = message, date= datetime.now(),email = email )
        db.session.add(entry)
        db.session.commit()
        mail.send_message('New message from ' + name,
                          sender=email,
                          recipients=[params['gmail-user']],
                          body = message + "\n" + phone)
    return render_template('contact.html', params =params)

if __name__ == '__main__':
    app.run(debug=True)

#

#return redirect('/dashboard')