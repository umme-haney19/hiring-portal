import os, sqlite3, secrets
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort, g
from werkzeug.security import generate_password_hash, check_password_hash
app=Flask(__name__)
app.secret_key=os.environ.get('SECRET_KEY') or secrets.token_hex(32)
app.config['DATABASE']=os.environ.get('DATABASE',os.path.join(app.root_path,'smarthire.db'))
def db():
    if 'db' not in g:
        g.db=sqlite3.connect(app.config['DATABASE']); g.db.row_factory=sqlite3.Row; g.db.execute('PRAGMA foreign_keys=ON')
    return g.db
@app.teardown_appcontext
def close(e):
    if 'db' in g: g.db.close()
def init():
    db().executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,password TEXT NOT NULL,role TEXT NOT NULL CHECK(role IN ('candidate','recruiter'))); CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY,owner INTEGER REFERENCES users(id),title TEXT NOT NULL,company TEXT NOT NULL,location TEXT NOT NULL,description TEXT NOT NULL); CREATE TABLE IF NOT EXISTS applications(id INTEGER PRIMARY KEY,job INTEGER REFERENCES jobs(id) ON DELETE CASCADE,candidate INTEGER REFERENCES users(id),status TEXT DEFAULT 'Pending',UNIQUE(job,candidate));'''); db().commit()
with app.app_context(): init()
@app.context_processor
def context():
    if 'csrf' not in session: session['csrf']=secrets.token_hex(24)
    return dict(csrf=session['csrf'])
@app.before_request
def protect():
    if request.method=='POST' and (not session.get('csrf') or not secrets.compare_digest(session['csrf'],request.form.get('csrf',''))): abort(400)
def role(r):
    def decorate(fn):
        @wraps(fn)
        def wrapped(*a,**kw):
            if not session.get('uid'): return redirect(url_for('login'))
            if session.get('role')!=r: abort(403)
            return fn(*a,**kw)
        return wrapped
    return decorate
@app.route('/')
def home():
    q=request.args.get('q','').strip(); term='%'+q+'%'
    jobs=db().execute('SELECT * FROM jobs WHERE title LIKE ? OR company LIKE ? OR location LIKE ? ORDER BY id DESC',(term,term,term)).fetchall()
    return render_template('home.html',jobs=jobs,q=q)
@app.route('/register',methods=['GET','POST'])
def register():
    if request.method=='POST':
        name,email,pw,r=[request.form.get(k,'').strip() for k in ('name','email','password','role')]
        if not name or '@' not in email or len(pw)<8 or r not in ('candidate','recruiter'): flash('Enter valid details and a password of at least 8 characters.')
        else:
            try:
                db().execute('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)',(name,email.lower(),generate_password_hash(pw),r)); db().commit(); return redirect(url_for('login'))
            except sqlite3.IntegrityError: flash('Email already registered.')
    return render_template('auth.html',register=True)
@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        u=db().execute('SELECT * FROM users WHERE email=?',(request.form.get('email','').strip().lower(),)).fetchone()
        if u and check_password_hash(u['password'],request.form.get('password','')):
            session.clear(); session.update(uid=u['id'],name=u['name'],role=u['role']); return redirect(url_for('dashboard'))
        flash('Invalid email or password.')
    return render_template('auth.html',register=False)
@app.post('/logout')
def logout(): session.clear(); return redirect(url_for('home'))
@app.route('/dashboard')
def dashboard():
    if not session.get('uid'): return redirect(url_for('login'))
    uid=session['uid']; recruiter=session['role']=='recruiter'
    if recruiter:
        jobs=db().execute('SELECT * FROM jobs WHERE owner=?',(uid,)).fetchall(); rows=db().execute('SELECT a.*,j.title,u.name,u.email FROM applications a JOIN jobs j ON j.id=a.job JOIN users u ON u.id=a.candidate WHERE j.owner=?',(uid,)).fetchall()
    else:
        jobs=[]; rows=db().execute('SELECT a.*,j.title,j.company FROM applications a JOIN jobs j ON j.id=a.job WHERE a.candidate=?',(uid,)).fetchall()
    return render_template('dashboard.html',jobs=jobs,rows=rows,recruiter=recruiter)
@app.route('/job/new',methods=['GET','POST'])
@app.route('/job/<int:jid>/edit',methods=['GET','POST'])
@role('recruiter')
def job(jid=None):
    old=db().execute('SELECT * FROM jobs WHERE id=? AND owner=?',(jid,session['uid'])).fetchone() if jid else None
    if jid and not old: abort(404)
    if request.method=='POST':
        values=[request.form.get(k,'').strip() for k in ('title','company','location','description')]
        if all(values):
            if jid: db().execute('UPDATE jobs SET title=?,company=?,location=?,description=? WHERE id=?',(*values,jid))
            else: db().execute('INSERT INTO jobs(title,company,location,description,owner) VALUES(?,?,?,?,?)',(*values,session['uid']))
            db().commit(); return redirect(url_for('dashboard'))
        flash('All fields are required.')
    return render_template('job.html',job=old)
@app.post('/job/<int:jid>/delete')
@role('recruiter')
def delete(jid):
    db().execute('DELETE FROM jobs WHERE id=? AND owner=?',(jid,session['uid'])); db().commit(); return redirect(url_for('dashboard'))
@app.post('/apply/<int:jid>')
@role('candidate')
def apply(jid):
    if not db().execute('SELECT id FROM jobs WHERE id=?',(jid,)).fetchone(): abort(404)
    try: db().execute('INSERT INTO applications(job,candidate) VALUES(?,?)',(jid,session['uid'])); db().commit(); flash('Application submitted.')
    except sqlite3.IntegrityError: flash('You already applied.')
    return redirect(url_for('home'))
@app.post('/status/<int:aid>')
@role('recruiter')
def status(aid):
    s=request.form.get('status');
    if s not in ('Pending','Shortlisted','Selected','Rejected'): abort(400)
    db().execute('UPDATE applications SET status=? WHERE id=? AND job IN (SELECT id FROM jobs WHERE owner=?)',(s,aid,session['uid'])); db().commit(); return redirect(url_for('dashboard'))
if __name__=='__main__': app.run()
