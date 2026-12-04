############# NO USE IN RENDER
from dotenv import load_dotenv
load_dotenv()
#############################
from flask import Flask,render_template,request,redirect,session,url_for,send_file,make_response
import random,json,os,my_cryptography,uuid,datetime
from cryptography.fernet import InvalidToken
import code_constructor as cc
import functions as funt

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY')
app.permanent_session_lifetime = datetime.timedelta(days=7)
app.config['SESSION_REFRESH_EACH_REQUEST'] = True
app.config.update(SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SECURE=True,SESSION_COOKIE_SAMESITE="Lax",SESSION_REFRESH_EACH_REQUEST=True)
temporary_data = {}

app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SECURE'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
# NEVER DISCOMMENT THE BELOW CODE WHEN YOU ARE REPAIRING THIS APP.!!!!!!!!!!!!!!
# @app.errorhandler(Exception)
# def handle_all_errors(e):
#    return render_template('error.html')

def log_check(permit=None):
    if ("user_id" not in session or "role" not in session or "real_role" not in session or "name" not in session or "ip" not in session or "session_token" not in session):
        return False
    if permit is not None:
        if permit != session['role']:
            return False
    if session["session_token"] == "ADMIN":
        return True
    if  session["session_token"] != "ADMIN" or session["session_token"] != "ADMISSION":
        conn,cursor = funt.Functions().data_base_function()
        cursor.execute("""SELECT SESSION_TOKEN FROM ACTIVE_SESSIONS WHERE USER_ID = ? AND USER_TYPE = ?""", (str(session["user_id"]), session["role"]))
        row = cursor.fetchone()
        funt.Functions().data_base_function(conn)
        if row is None or row[0] != session["session_token"]:
            session.clear()
            return False
    return True

@app.route("/", methods=["GET","POST"])
def welcome_page():
    if request.method == "POST":
        role_code = '<option value="STUDENT">STUDENT</option><option value="TEACHER">TEACHER</option><option value="ADMIN">ADMIN [OPERATOR MODE]</option>'
        conn,cursor = funt.Functions().data_base_function()
        log_type = request.form.get('LOG_TYPE')
        U_N = request.form.get('USER_NAME')
        PWD = request.form.get('PWD')
        if funt.LOGIN().check_pwd(log_type, U_N, PWD):
            if log_type == 'STUDENT':
                cursor.execute('SELECT Name FROM STUDENT_DATA WHERE Adm_ID = ?', (U_N,))
                row = cursor.fetchone()
            elif log_type == "TEACHER":
                cursor.execute('SELECT Name FROM TEACHER_DATA WHERE ID = ?', (U_N,))
                row = cursor.fetchone()
            else:
                row = ('ADMIN',)
            cursor.execute('SELECT * FROM BLOCK_USER WHERE USER_ID = ? AND USER_TYPE = ?',(U_N,log_type))
            if cursor.fetchone() is not None:
                funt.Data().data_base_function()
                return render_template("index.html",error="""<div class="warning">USER NAME IS BLOCKED BY APP ADMIN.!!! FOR ANY ISSUE CONTACT <a style="text-decoration:none;" href="https://wa.me/9897432207" target="_blank">+919897432207</a> OR <a style="text-decoration:none;" href="https://wa.me/8273998585" target="_blank">+918273998585</a>.</div>""",role=role_code)
            his=''
            ip = request.form.get('ip_address')

            ####session & cookies work
            session.clear()
            session.permanent = True
            session["user_id"] = U_N
            session["role"] = log_type
            session["real_role"] = log_type
            session["name"] = row
            session['ip'] = ip
            session_token = uuid.uuid4().hex
            session["session_token"] = session_token
            cursor.execute("""INSERT INTO ACTIVE_SESSIONS(USER_ID, USER_TYPE, SESSION_TOKEN) VALUES (?, ?, ?) ON CONFLICT(USER_ID, USER_TYPE) DO UPDATE SET SESSION_TOKEN = excluded.SESSION_TOKEN""", (str(U_N), log_type, session_token))
            funt.Data().data_base_function(conn)
            response = make_response(redirect(url_for('dashboard')))
            response.delete_cookie('remember_login_id')
            response.delete_cookie('remember_login_pwd')
            response.delete_cookie('remember_login_role')
            # Cookie expires in 30 days
            response.set_cookie('remember_login_id', str(U_N), max_age=30*24*60*60,httponly=True,samesite='Lax')  
            response.set_cookie('remember_login_pwd', str(my_cryptography.log_pin_encrypt(PWD)), max_age=30*24*60*60,httponly=True,samesite='Lax')
            response.set_cookie('remember_login_role', log_type, max_age=30*24*60*60,httponly=True,samesite='Lax')
            ####

            if session['role'] != 'ADMIN':
                conn,cursor = funt.Functions().data_base_function()
                #close app
                cursor.execute('SELECT DATA FROM STATUS_TABLE WHERE TYPE = "CLOSE APP";')
                close_data = cursor.fetchone()
                if close_data is None:
                    pass
                else:
                    if close_data[0] in ["MAINTENANCE","SLEEP"]:
                        session.clear()
                        funt.Data().data_base_function(conn)
                        return f'<h1 style="text-align:center;">THE APP IS CLOSED DUE TO {close_data[0]}</h1>'
                    else:
                        pass
                    
                cursor.execute('SELECT HISTORY FROM LOG_HISTORY WHERE USER_ID = ? AND USER_TYPE = ?',(U_N,log_type))
                data = cursor.fetchone()
                if data is None:
                    cursor.execute('INSERT INTO LOG_HISTORY(USER_ID,USER_TYPE,HISTORY) VALUES(?,?,?)',(U_N,log_type,''))
                else:
                    his = data[0]
                d,t = funt.Functions().get_date_time()
                his += f';{ip.replace(',','').replace(';','')},{str(d).replace(',','').replace(';','')},{str(t).replace(',','').replace(';','')}'
                cursor.execute('UPDATE LOG_HISTORY SET HISTORY = ? WHERE USER_ID = ? AND USER_TYPE = ?',(his,U_N,log_type))
                funt.Data().data_base_function(conn)
            return response#####
        return render_template("index.html",error="""<div class="warning">EITHER USER NAME OR PASSWORD IS WRONG!!!</div>""",role=role_code)
    saved_username = str(request.cookies.get('remember_login_id',''))
    saved_password = str(request.cookies.get('remember_login_pwd',''))
    saved_role = str(request.cookies.get('remember_login_role',''))
    if saved_username.strip() is not None and saved_password.strip() is not None and saved_role.strip() is not None:
        te,ad,st = '','',''
        if saved_role == "STUDENT":
            st = 'selected'
        elif saved_role == "TEACHER":
            te = 'selected'
        else:
            ad = 'selected'
        return render_template("index.html",user_name=saved_username,user_password=my_cryptography.log_pin_decypt(saved_password),role=f'''<option value="STUDENT" {st}>STUDENT</option><option value="TEACHER" {te}>TEACHER</option><option value="ADMIN" {ad}>ADMIN [OPERATOR MODE]</option>''')
    return render_template("index.html",role=role_code)

@app.route("/dashboard", methods=["GET","POST"])
def dashboard():
    if log_check():
        conn,cursor = funt.Data().data_base_function()
        admin = ""
        if session['real_role'] == "ADMIN":
            admin = """<label style="color:red;font-size:30px;font-weight:bold;">ADMIN USER LOGGED..</label>"""
        if session["role"] == "STUDENT":
            birthday_code = ''
            cursor.execute('SELECT Name,Father,Mother,Gender,Class,DOB,Address,MOBILE FROM STUDENT_DATA WHERE Adm_ID = ?',(session['user_id'],))
            Name,Father,Mother,gender,Class,DOB,Address,MOBILE = cursor.fetchone()
            if gender.upper() != "MALE" and gender.upper() != "FEMALE":
                gender_code = '<i class="fa fa-user"></i>'
            else:
                gender_code = f'<img src="static/images/{gender.lower()}_user.png" alt="{gender.upper()}">'
            if str(funt.Functions().get_date_time()[0])[5:] == str(DOB)[5:]:
                birthday_code = f'''
<center><div style="width:80%;color:red;font-size:20px;border:2px solid blue;margin:10px 10px;padding:12px 20px;text-align:center;">
<img src="static/images/cakeicon.png" alt="Birthday" width="100" height="100"><br>
<b style="color:blue;">HAPPY BIRTHDAY !!!</b><br>
DEAR {Name}, <br>
HAPPY BIRTHDAY TO A WONDERFUL STUDENT!!!<br>
MAY YOUR JOURNEY AHEAD OF FULL OF ACHIEVEMENTS AND HAPPINESS.
</div></center><hr>
'''
            funt.Data().data_base_function(conn)
            return render_template("student/dashboard.html",admin=admin,info=f'''<div id="user_info">{gender_code}<br><br>NAME:- <font>{Name.upper()}</font><br>FATHER NAME:- <font>{Father.upper()}</font><br>MOTHER NAME:- <font>{Mother.upper()}</font><br>CLASS :- <font>{Class}</font><br>ADDRESS :- <font>{Address.upper()}</font><br>D.O.B. :- <font>{DOB.upper()}</font><br>MOBILE NO.:- <font>{MOBILE}</font>''',birthday=birthday_code)
        elif session["role"] == "TEACHER":
            cursor.execute('SELECT Name,Father,Mother,Mobile,Gender FROM TEACHER_DATA WHERE ID = ?',(session['user_id'],))
            Name,Father,Mother,Mobile,gender = cursor.fetchone()
            if gender.upper() != "MALE" and gender.upper() != "FEMALE":
                gender_code = '<i class="fa fa-user"></i>'
            else:
                gender_code = f'<img src="static/images/{gender.lower()}_user.png" alt="{gender.upper()}">'
            funt.Data().data_base_function(conn)
            return render_template("teacher/dashboard.html",admin=admin,info=f'''<div id="user_info">{gender_code}<br><br>NAME:- <font>{Name.upper()}</font><br>FATHER NAME:-<font>{Father.upper()}</font><br>MOTHER NAME:-<font>{Mother.upper()}</font><br>MOBILE NO.:-<font>{Mobile}</font>''')
        elif session["role"] == "ADMIN":
            universal_code = ''
            funt.Data().data_base_function(conn)
            if 'universal_admin' not in session:
                universal_code = '''<b><i><u>NOTE:-</u> <font style="color: red;">FIRST LOGIN UNIVERSAL ADMIN.</font></i></b><br>'''
            else:
                universal_code=f'''
                <a href="{url_for('command_box')}"><button id="dash_btn"><b id="btn"><i class="fa fa-terminal"></i></b><br><br>COMMAND BOX</button></a>
                <a href="{url_for('close_app')}"><button id="dash_btn"><b id="btn"><i class="fa fa-clock-o"></i></b><br><br>CLOSE APP</button></a>'''
            return render_template("admin/dashboard.html",universal_code=universal_code)
    else:
        return redirect(url_for("welcome_page"))

@app.route('/logout')
def logout():
    if (session['real_role'] != session['role']) and session['real_role'] == "ADMIN":
        session['role'] = session['real_role']
        session['name'] = 'ADMIN'
        session["user_id"] = 1
        return redirect(url_for('dashboard'))
    else:
        conn,cursor = funt.Functions().data_base_function()
        cursor.execute('DELETE FROM ACTIVE_SESSIONS WHERE USER_ID = ? AND USER_TYPE = ?',(str(session["user_id"]), session["role"]))
        funt.Functions().data_base_function(conn)
        session.clear()
        # response = make_response(redirect(url_for('welcome_page')))
        # response.delete_cookie('remember_login_id')
        # response.delete_cookie('remember_login_pwd')
        # response.delete_cookie('remember_login_role')
        # return response ##### not want to remove after logout.
        return redirect(url_for('welcome_page'))

@app.route('/confirmation',methods=['GET'])
def confirmation():
    if log_check():
        return redirect(url_for('dashboard'))
    else:
        return redirect(url_for('logout'))
    
@app.route('/notifications')
def noti_view():
    if log_check():
        return render_template('notifications.html',code=cc.Notifications().notifications_creater())
    else:
        return redirect(url_for('logout'))

# @app.route('/videos')
# def videos():
#     if log_check():
#         return render_template('videos.html',code=cc.Videos_Sender().videos_creater())
#     else:
#         return redirect(url_for('logout'))

@app.route("/report_card",methods=["GET","POST"])
def report_card():
    if log_check():
        if session["role"] == "STUDENT":
            return render_template("student/functions/report_card.html",code=cc.Report_card().view_report_card(session['user_id']))
        
        elif session["role"] == "TEACHER":
            if request.method == "POST":
                conn,cursor = funt.Data().data_base_function()
                c_class = request.form.get('c_class')
                re_type = request.form.get('stage')
                # here "st" in stage like select class, select student not terms 1 & 2
                if re_type == "st1":
                    funt.Data().data_base_function(conn)
                    return render_template("teacher/functions/report_card.html",code=cc.Report_card().select_st(c_class))
                st_id = request.form.get('st_del')

                if re_type == "st2":
                    funt.Data().data_base_function(conn)
                    return render_template("teacher/functions/report_card.html",code=cc.Report_card().teach_st(int(re_type[2]),st_id,c_class))
                
                data = ''
                for i in range(len(cc.content_creator().subject_list(c_class))):
                    var = (f't{i+1}_1',f't{i+1}_2',f't{i+1}_3',f't{i+1}_4')
                    data += f'{request.form.get(var[0])},{request.form.get(var[1])},{request.form.get(var[2])},{request.form.get(var[3])};'
                data = data[:-1]
                #to create row
                cursor.execute('SELECT * FROM EXAM_DATA WHERE Adm_ID = ?',(st_id,))
                if cursor.fetchone() is None:
                    sub = ''
                    cursor.execute('SELECT CLASS FROM STUDENT_DATA WHERE Adm_ID = ?',(st_id,))
                    for _ in range(len(cc.content_creator().subject_list(cursor.fetchone()[0]))):
                        sub += ',,,;'
                    sub = sub[:-1]
                    cursor.execute('INSERT INTO EXAM_DATA VALUES (?,?,?)',(st_id,sub,sub))
                    conn.commit()

                if re_type == "st3":
                    cursor.execute(f'UPDATE EXAM_DATA SET TERM_1 = ? WHERE Adm_ID = ?',(data,st_id))
                    funt.Data().data_base_function(conn)
                    return render_template("teacher/functions/report_card.html",code=cc.Report_card().teach_st(int(re_type[2]),st_id,c_class)) 
                if re_type == "st4":
                    cursor.execute(f'UPDATE EXAM_DATA SET TERM_2 = ? WHERE Adm_ID = ?',(data,st_id))
                    funt.Data().data_base_function(conn)
                    return render_template("teacher/functions/report_card.html",code=cc.Report_card().select_st(c_class))
                funt.Data().data_base_function(conn)
            return render_template("teacher/functions/report_card.html")
        
        elif session["role"] == "ADMIN":
            if request.method == "POST":
                c_class = request.form.get('c_class')
                re_type = request.form.get('stage')
                if re_type == "st1":
                    return render_template("admin/functions/report_card.html",code=cc.Report_card().select_st(c_class))
                elif re_type == "st2":
                    st_id = request.form.get('st_del')
                    return render_template("admin/functions/report_card.html",code=cc.Report_card().view_report_card(st_id,user_type='ADMIN'))
            return render_template("admin/functions/report_card.html")
        else:
            return redirect(url_for('logout'))
    else:
        return redirect(url_for('logout'))

@app.route('/change_pwd',methods=["GET","POST"])
def change_pwd():
    if log_check():
        if session['role'] == "STUDENT" or session['role'] == "TEACHER":
            if request.method == "POST":
                if funt.Functions().change_pwd(user_id=session['user_id'],user_type=session['role'],pwd=request.form.get('con_pwd')):
                    return render_template('change_pwd.html',error='PASSWORD CHANGED SUCCESSFULLY.')
                else:
                    return render_template('change_pwd.html',error='PASSWORD NOT CHANGED.')
            return render_template('change_pwd.html')
        elif session['role'] == "ADMIN":
            if request.method == "POST":
                if funt.Functions().change_pwd(request.form.get('ID'),request.form.get('user_type'),request.form.get('con_pwd')):
                    return render_template('admin/functions/change_pwd.html',error='PASSWORD CHANGED SUCCESSFULLY.')
                else:
                    return render_template('admin/functions/change_pwd.html',error='PASSWORD NOT CHANGED.')
            return render_template('admin/functions/change_pwd.html')
    else:
        return redirect(url_for('logout'))

@app.route('/time_table',methods=["GET","POST"])
def time_table():
    if log_check():
        conn,cursor = funt.Data().data_base_function()
        if session['role'] == "STUDENT":
            cursor.execute('SELECT Class FROM STUDENT_DATA WHERE Adm_ID = ?',(session['user_id'],))
            c_class = str(cursor.fetchone()[0])
            funt.Data().data_base_function(conn)
            return render_template('time_table.html',code=cc.Online_classes().table_code(c_class))
        elif session['role'] == "TEACHER":
            if request.method == "POST":
                return render_template('teacher/functions/time_table.html',code=cc.Online_classes().table_code(request.form.get('st_class')))
            return render_template('teacher/functions/time_table.html')
    else:
        return redirect(url_for('logout'))

@app.route('/complains',methods=["GET","POST"])
def complains():
    if log_check():
        conn,cursor = funt.Data().data_base_function()
        if session['role'] == "STUDENT" or session['role'] == "TEACHER":
            if request.method == "POST":
                d,t = funt.Functions().get_date_time()
                cursor.execute('INSERT INTO COMPLAINS(USER_ID,USER_TYPE,COMPLAIN,DATE,TIME) VALUES(?,?,?,?,?)',(session['user_id'],session['role'],request.form.get('complain'),d,t))
                funt.Data().data_base_function(conn)
                return render_template('complain.html',comment='<b><label>COMPLAIN SENDED SUCCESSFULLY.</b></label>',code='''<form action="/complains" method="post">
        <textarea id="nor_input" rows="5" placeholder="ENTER YOUR COMPLAIN........." name="complain" required></textarea>
        <button id="nor_btn">SUBMIT</button></form>''')
            funt.Data().data_base_function(conn)
            return render_template('complain.html',code='''<form action="/complains" method="post">
        <textarea id="nor_input" rows="5" placeholder="ENTER YOUR COMPLAIN........." name="complain" required></textarea>
        <button id="nor_btn">SUBMIT</button></form>''')
        elif session['role'] == 'ADMIN':
            if request.method == "POST":
                sr = request.form.get('comp_sr')
                cursor.execute('DELETE FROM COMPLAINS WHERE SR = ?',(sr,))
            funt.Data().data_base_function(conn)
            return render_template('complain.html',code=cc.Complains().admin_complain_code())
        else:
            funt.Data().data_base_function(conn)
            return redirect(url_for('logout'))
    else:
        return redirect(url_for('logout'))

#STUDENT
@app.route('/homework')
def homework_view():
    if log_check('STUDENT'):
        conn,cursor = funt.Data().data_base_function()
        cursor.execute('SELECT CLASS FROM STUDENT_DATA WHERE Adm_ID = ?',(session['user_id'],))
        st_class = cursor.fetchone()[0]
        funt.Data().data_base_function(conn)
        return render_template("student/functions/hw.html",code=cc.Homework().hw_code(st_class))
    else:
        return redirect(url_for('logout'))

@app.route('/student_online_classes',methods=['GET',"POST"])
def student_online_classes():
    if log_check('STUDENT'):
        conn,cursor = funt.Data().data_base_function()
        cursor.execute('SELECT Class FROM STUDENT_DATA WHERE Adm_ID = ?;',(session['user_id'],))
        st_class = cursor.fetchone()[0]
        funt.Data().data_base_function(conn)
        return render_template('student/functions/online_classes.html',code=cc.Online_classes().student_code_online(st_class,funt.Functions().get_day()))
    else:
        return redirect(url_for('logout'))

@app.route('/attendance',methods=["GET","POST"])
def st_attendance():
    if log_check('STUDENT'):
        conn,cursor = funt.Data().data_base_function()
        cursor.execute('SELECT Class FROM STUDENT_DATA WHERE Adm_ID = ?;',(session['user_id'],))
        st_class = cursor.fetchone()[0]
        funt.Data().data_base_function(conn)
        if request.method == "POST":
            return render_template('student/functions/attendance.html',subj_opt=cc.Attandance().subject_opt(st_class),attendance_list=cc.Attandance().load_student_attendance(session['user_id'],request.form.get('month'),request.form.get('subject')))
        return render_template('student/functions/attendance.html',subj_opt=cc.Attandance().subject_opt(st_class))
    else:
        return redirect(url_for('logout'))

@app.route('/class_tests',methods=["GET","POST"])
def student_class_test():
    if log_check('STUDENT'):
        st_id = session['user_id']
        return render_template('student/functions/tests.html',code=cc.Tests().test_manual_student(st_id))
    else:
        return redirect(url_for('logout'))

@app.route('/testpaper',methods=["GET","POST"])
def testpaper():
    if log_check('STUDENT'):
        test_id = request.form.get('test_id')
        return render_template('student/functions/testpaper.html',code=cc.Tests().generate_test_code(test_id))
    else:
        return redirect(url_for('logout'))

@app.route('/test_submittion',methods=["POST","GET"])
def test_submittion():
    if log_check('STUDENT'):
        conn,cursor = funt.Data().data_base_function()
        test_id = request.form.get('test_id')
        li = request.form.to_dict(flat=True)
        li.pop('test_id')
        ans = ''
        for ques,item in li.items():
            ans+=f'{ques.replace('ans?=','').replace('?next?=/','').strip()}ans?={item.replace('ans?=','').replace('?next?=/','').strip()}?next?=/'
        ans = ans[:-8]
        cursor.execute('INSERT INTO STUDENT_TEST_DATA VALUES(?,?,?,?)',(test_id,int(session['user_id']),ans,''))
        funt.Data().data_base_function(conn)
        return render_template('confirmation.html')
    else:
        return redirect(url_for('logout'))

#TEACHER
@app.route('/test_generator',methods=["GET"])
def test_generator():
    if log_check('TEACHER'):
        return render_template('teacher/functions/test_generator.html')
    else:
        return redirect(url_for('logout'))

@app.route('/test_generator/test_del',methods=["GET","POST"])
def test_del():
    if log_check('TEACHER'):
        testdata = request.form.get("TEST_DATA_INPUT")
        conn,cursor = funt.Data().data_base_function()
        cursor.execute('SELECT TEST_ID FROM TEST_DATA;')
        test_id_list = []
        for row in cursor.fetchall():
            test_id_list.append(row[0])
        funt.Data().data_base_function(conn)
        while True:
            test_id = random.randint(100000000000000,999999999999999)
            if test_id not in test_id_list:
                break
        return render_template('teacher/functions/test_del.html',code=testdata,test_id=test_id)
    else:
        return redirect(url_for('logout'))
    
@app.route("/test_generator/test_del/test_sending_confirmation",methods=["POST","GET"])
def test_data_storage():
    if log_check('TEACHER'):
        conn,cursor = funt.Data().data_base_function()
        time = f'{str(request.form.get("test_time")).strip()}:00'
        cursor.execute("INSERT INTO TEST_DATA(TEST_ID,DATA,DATE,TIME,SUBJECT,CLASS,TOTAL_MARKS,T_ID) VALUES(?,?,?,?,?,?,?,?)",
        (request.form.get("test_id"),request.form.get("TEST_DATA_INPUT"),request.form.get("test_date"),time,request.form.get('test_subject'),request.form.get('test_class'),request.form.get('marks'),session['user_id']))
        funt.Data().data_base_function(conn)
        return render_template('confirmation.html')
    else:
        return redirect(url_for('logout'))

@app.route('/student_test_data',methods=["GET","POST"])
def student_test_data():
    if log_check('TEACHER'):
        if request.form.get('stage') == "st1":
            return render_template('teacher/functions/test_data.html',opt_code=cc.Tests().test_ids_teacher(int(session['user_id']),request.form.get('c_class')))
        if request.form.get('stage') == "st2":
            return render_template('teacher/functions/test_data.html',code=cc.Tests().teacher_test_checker(request.form.get('test_id')))
        if request.form.get('stage') == 'st3':
            conn,cursor = funt.Data().data_base_function()
            data_dic = request.form.to_dict(flat=True)
            data_dic.pop('stage')
            try:
                i=1
                while True:
                    data_dic.pop(f'answer{i}')
                    i +=1
            except:
                pass 
            for student,item in data_dic.items():
                Adm_ID = int(student.split('marks_')[1])
                cursor.execute('UPDATE STUDENT_TEST_DATA SET OBTAIN_MARKS = ? WHERE Adm_ID = ?',(int(item),Adm_ID))
            funt.Data().data_base_function(conn)
            return render_template('confirmation.html')
        return render_template('teacher/functions/test_data.html')
    else:
        return redirect(url_for('logout'))


@app.route('/homework_sender',methods=["GET","POST"])
def teacher_hw_sender():
    if log_check('TEACHER'):
        if request.method == 'POST':
            conn,cursor = funt.Data().data_base_function()
            # HW_ID_LIST = []
            # cursor.execute('SELECT HW_ID FROM HW_DATA;')
            # for row in cursor.fetchall():
            #     HW_ID_LIST.append(row[0])
            # while True:
            #     hw_id = random.randint(100000000000000,999999999999999)
            #     if hw_id not in HW_ID_LIST:
            #         break
            # hw_file = request.files['hw_file']
            # if hw_file:
            #     path = f'static/homework_file/{hw_id}.pdf'
            #     hw_file.save(path)
            # else:
            #     path = None
            path = None
            d,t = funt.Functions().get_date_time()
            cursor.execute('INSERT INTO HW_DATA(HW_CLASS,HW_TEXT,HW_FILE_PATH,HW_DATE,HW_TIME,T_ID) VALUES(?,?,?,?,?,?)',
            (request.form.get('hw_class'),request.form.get('hw_text'),path,d,t,session['user_id'])) 
            funt.Data().data_base_function(conn)
            return render_template('confirmation.html')
        return render_template('teacher/functions/hw_sender.html')
    else:
        return redirect(url_for('logout'))

@app.route('/student_attendance',methods=["POST","GET"]) 
def st_attendance_teacher():
    if log_check('TEACHER'):
        if request.method == "POST":
            conn,cursor = funt.Data().data_base_function()
            d,_ = funt.Functions().get_date_time()
            cursor.execute('SELECT REASON FROM HOLIDAYS WHERE DATE = ?',(d,))
            holi = cursor.fetchone()
            if holi is not None:
                return render_template('teacher/functions/attendance.html',code=f"<h2>TODAY IS HOLIDAY!!!<br>DUE TO {holi[0]}</h2>")
            re_type = request.form.get('stage')
            c_class = request.form.get('st_class')
            # if re_type == "st1":
            #     funt.Data().data_base_function()
            #     return render_template('teacher/functions/attendance.html',code=cc.Attandance().load_sub(c_class))
            # sub =  request.form.get('subject')
            sub = 'ALL'###########
            if re_type == "st2":
                funt.Data().data_base_function()
                return render_template('teacher/functions/attendance.html',code2=cc.Attandance().load_attendance_teacher(c_class,sub))
            date,_ = funt.Functions().get_date_time()
            if re_type == "st3":
                cursor.execute('SELECT Adm_ID FROM STUDENT_DATA WHERE Class = ?',(c_class,))
                at_data  = cursor.fetchall()
                date,_ = funt.Functions().get_date_time()
                for item in at_data:
                    cursor.execute('SELECT Status FROM ATTENDANCE WHERE Adm_ID = ? AND Date = ? AND Subject = ?',(item[0],date,sub))
                    stat = cursor.fetchone()
                    if stat is None:
                        cursor.execute('INSERT INTO ATTENDANCE VALUES(?,?,?,?)',(item[0],date,sub,request.form.get(str(item[0]))))
                    else:
                        cursor.execute('UPDATE ATTENDANCE SET Status = ? WHERE Adm_ID = ? AND Date = ? AND Subject = ?',(request.form.get(str(item[0])),item[0],date,sub))
                funt.Data().data_base_function(conn)
                return render_template('teacher/functions/attendance.html')
        return render_template('teacher/functions/attendance.html')
    else:
        return redirect(url_for('logout'))

@app.route('/online_classes_teacher',methods=["GET","POST"])
def online_classes_teacher():
    if log_check('TEACHER'):
        return render_template('teacher/functions/online_classes.html',code=cc.Online_classes().table_code(teacher_entity=True))
    else:
        return redirect(url_for('logout'))

#ADMIN
@app.route('/universal_admin_login',methods=["GET","POST"])
def universal_admin_login():
    if log_check('ADMIN'):
        if request.method == "POST":
            if str(request.form.get('pin')).strip() == my_cryptography.log_pin_decypt(my_cryptography.universal_admin_log_pass()):
                session['universal_admin'] = True
                return redirect(url_for('dashboard'))
            else:
                return redirect(url_for('dashboard'))
    else:
        return redirect(url_for('logout'))

@app.route('/command_box',methods=["GET","POST"])
def command_box():
    if log_check('ADMIN'):
        if 'universal_admin' in session:
            if request.method == "POST":
                output,error = funt.Functions().command_box(str(request.form.get('command')).strip())
                return render_template('admin/functions/command_box.html',output=output,error=error)
            return render_template('admin/functions/command_box.html')
        else:
            return redirect(url_for('dashboard'))
    else:
        return redirect(url_for('logout'))

@app.route('/noti_sender',methods=['GET','POST'])
def noti_sender():
    if log_check('ADMIN'):
        if request.method == "POST":
            d,t = funt.Functions().get_date_time()
            conn,cursor = funt.Functions().data_base_function()
            capt = request.form.get('noti').strip().replace('<---ENTER--->','<br>').upper()
            cursor.execute('INSERT INTO MEDIA_DATA(MEDIA_TYPE,DATE,TIME,CAPTION) VALUES(?,?,?,?)',('NOTIFICATION',d,str(t).strip()[:-3],capt))
            funt.Functions().data_base_function(conn)
            return render_template('confirmation.html')
        return render_template('admin/functions/notification_sender.html')
    else:
        return redirect(url_for('logout'))

# @app.route('/admin_video_sender',methods=["GET","POST"])
# def admin_video_sender():
#     if log_check('ADMIN'):
#         if request.method == "POST":
#             conn,cursor = funt.Functions().data_base_function()
#             capt = request.form.get('caption')
#             video_ = request.files['video']
#             if video_.content_type != 'video/mp4':
#                 return render_template('admin/functions/videos_sender.html',status='FILE IS NOT IN MP4!!!',caption=capt)
#             video_.seek(0,2)
#             size = video_.tell()
#             video_.seek(0)
#             if size > 1024 * 1024 * 10: #10MB
#                 return render_template('admin/functions/videos_sender.html',status='FILE IS LARGER THAN 10MB!!!',caption=capt)
#             d,t = funt.Functions().get_date_time()
#             cursor.execute('INSERT INTO MEDIA_DATA VALUES(?,?,?,?,?)',('VIDEO',d,str(t).strip()[:-3],capt,video_))
#             funt.Functions().data_base_function(conn)
#             return render_template('confirmation.html')
#         return render_template('admin/functions/videos_sender.html')
#     else:
#         return redirect(url_for('logout'))

@app.route('/add_student',methods=["GET","POST"])
def add_student():
    if log_check('ADMIN'):
        if request.method == "POST":
            conn,cursor = funt.Data().data_base_function()
            ST_ID = int(request.form.get('st_adm'))
            ST_NAME = request.form.get('st_name')
            ST_FATHER = request.form.get('st_ft_name')
            ST_MOTHER = request.form.get('st_mt_name')
            ST_GENDER = request.form.get('st_gender')
            ST_CLASS = request.form.get('st_class')
            ST_DOB = request.form.get('st_dob')
            ST_ADDRESS = request.form.get('st_add')
            ST_MOBILE = int(request.form.get('st_mob'))
            ST_ADHAAR = int(request.form.get('st_adhaar'))
            ST_PEN = int(request.form.get('st_pen'))
            r_pwd = request.form.get('st_pwd')
            ST_PWD = funt.Functions().crt_pwd(r_pwd)
            ST_DATA_LI1 = []
            ST_DATA_LI2 = []
            ST_DATA_LI3 = []
            cursor.execute('SELECT Adm_ID,Adhaar,PEN FROM STUDENT_DATA;')
            for row in cursor.fetchall():
                ST_DATA_LI1.append(row[0])
                ST_DATA_LI2.append(row[1])
                ST_DATA_LI3.append(row[2])
            if ST_ID in ST_DATA_LI1:
                return render_template('admin/functions/add_st.html',error="STUDENT ID ALREADY TAKEN. (ENTER ANOTHER ADMISSION NO.)!!!",
                e1=ST_NAME,e2=ST_FATHER,e3=ST_MOTHER,e4=ST_CLASS,e5=ST_DOB,e6=ST_ADDRESS,e7=ST_MOBILE,e8=ST_ADHAAR,e9=ST_PEN,e11=r_pwd,e12=ST_GENDER)
            if ST_ADHAAR in ST_DATA_LI2:
                return render_template('admin/functions/add_st.html',error="STUDENT ADHAAR ALREADY REGISTERED!!!",
                e1=ST_NAME,e2=ST_FATHER,e3=ST_MOTHER,e4=ST_CLASS,e5=ST_DOB,e6=ST_ADDRESS,e7=ST_MOBILE,e9=ST_PEN,e10=ST_ID,e11=r_pwd,e12=ST_GENDER)
            if ST_PEN in ST_DATA_LI3:
                return render_template('admin/functions/add_st.html',error="STUDENT PEN IS ALREADY REGISTERED!!!",
                e1=ST_NAME,e2=ST_FATHER,e3=ST_MOTHER,e4=ST_CLASS,e5=ST_DOB,e6=ST_ADDRESS,e7=ST_MOBILE,e8=ST_ADHAAR,e10=ST_ID,e11=r_pwd,e12=ST_GENDER)
            cursor.execute('SELECT * FROM RESTORE_DATA WHERE user_type = "STUDENT" AND ID = ?',(ST_ID,))
            if cursor.fetchone() is not None:
                return render_template('admin/functions/add_st.html',error="STUDENT ID IS IN RESTORE DATA [THIS IS NOT PERMITTED IN CURRENT SESSION]. (ENTER ANOTHER ADMISSION NO.)!!!",
                e1=ST_NAME,e2=ST_FATHER,e3=ST_MOTHER,e4=ST_CLASS,e5=ST_DOB,e6=ST_ADDRESS,e7=ST_MOBILE,e8=ST_ADHAAR,e9=ST_PEN,e11=r_pwd,e12=ST_GENDER)
            cursor.execute('INSERT INTO STUDENT_DATA(Adm_ID,Name,Father,Mother,Gender,CLASS,DOB,Address,MOBILE,Adhaar,PEN) VALUES(?,?,?,?,?,?,?,?,?,?,?);',
            (ST_ID,ST_NAME,ST_FATHER,ST_MOTHER,ST_GENDER,ST_CLASS,ST_DOB,ST_ADDRESS,ST_MOBILE,ST_ADHAAR,ST_PEN))
            cursor.execute('INSERT INTO PASSWORDS(LOG_TYPE,USER_ID,PASSWORD) VALUES(?,?,?)',('STUDENT',ST_ID,ST_PWD))
            val = ''
            for item in cc.content_creator().subject_list(ST_CLASS):
                val += ',,,;'
            val = val[:-1]
            cursor.execute('INSERT INTO EXAM_DATA VALUES(?,?,?)',(ST_ID,val,val))
            d,t = funt.Functions().get_date_time()
            cursor.execute('INSERT INTO LOG_HISTORY VALUES(?,?,?)',(ST_ID,'STUDENT',f'CREATED,{d},{t}'))
            funt.Data().data_base_function(conn)
            return render_template('confirmation.html')
        return render_template('admin/functions/add_st.html')
    else:
        return redirect(url_for('logout'))
    
@app.route('/add_teacher',methods=["GET","POST"])
def add_teacher():
    if log_check('ADMIN'):
        if request.method == "POST":
            conn,cursor = funt.Data().data_base_function()
            T_ID_ = int(request.form.get('T_ID'))
            T_NAME = request.form.get('T_name')
            T_FATHER = request.form.get('T_ft_name')
            T_MOTHER = request.form.get('T_mt_name')
            T_GENDER = request.form.get('T_gender')
            T_DOB = request.form.get('T_dob')
            T_ADDRESS = request.form.get('T_add')
            T_MOBILE = request.form.get('T_mob')
            T_ADHAAR = request.form.get('T_adhaar')
            r_pwd = request.form.get('T_pwd')
            T_PWD = funt.Functions().crt_pwd(r_pwd)
            cursor.execute("SELECT ID,Adhaar FROM TEACHER_DATA;")
            T_DATA_LI1 = []
            T_DATA_LI2 = []
            for row in cursor.fetchall():
                T_DATA_LI1.append(row[0])
                T_DATA_LI2.append(str(row[1]))
            if T_ID_ in T_DATA_LI1:
                return render_template('admin/functions/add_t.html',error="TEACHER ID ALREADY TAKEN!!!",
                e1=T_NAME,e2=T_FATHER,e3=T_MOTHER,e4=T_ADDRESS,e5=T_DOB,e6=T_ADHAAR,e8=r_pwd,e9=T_MOBILE,e10=T_GENDER)
            if T_ADHAAR in T_DATA_LI2:
                return render_template('admin/functions/add_t.html',error="TEACHER ADHAAR IS ALREADY REGISTERED!!!"
                ,e1=T_NAME,e2=T_FATHER,e3=T_MOTHER,e4=T_ADDRESS,e5=T_DOB,e7=T_ID_,e8=r_pwd,e9=T_MOBILE,e10=T_GENDER)
            cursor.execute('SELECT * FROM RESTORE_DATA WHERE User_type = "TEACHER" AND ID = ?',(T_ID_,))
            if cursor.fetchone() is not None:
                return render_template('admin/functions/add_t.html',error="TEACHER ID IS IN RESTORE DATA [THIS IS NOT PERMITTED IN CURRENT SESSION]. (ENTER ANOTHER ID)!!!",
                e1=T_NAME,e2=T_FATHER,e3=T_MOTHER,e4=T_ADDRESS,e5=T_DOB,e6=T_ADHAAR,e8=r_pwd,e9=T_MOBILE,e10=T_GENDER)
            cursor.execute('INSERT INTO TEACHER_DATA(ID,Name,Father,Mother,Gender,DOB,Address,MOBILE,Adhaar) VALUES(?,?,?,?,?,?,?,?,?);',
            (T_ID_,T_NAME,T_FATHER,T_MOTHER,T_GENDER,T_DOB,T_ADDRESS,T_MOBILE,T_ADHAAR))
            cursor.execute('INSERT INTO PASSWORDS(LOG_TYPE,USER_ID,PASSWORD) VALUES(?,?,?);',("TEACHER",T_ID_,T_PWD))
            d,t = funt.Functions().get_date_time()
            cursor.execute('INSERT INTO LOG_HISTORY VALUES(?,?,?)',(T_ID_,'TEACHER',f'CREATED,{d},{t}'))
            funt.Data().data_base_function(conn)
            return render_template('confirmation.html')
        return render_template('admin/functions/add_t.html')
    else:
        return redirect(url_for('logout'))

@app.route("/student_manual",methods=["GET","POST"])
def student_manual():
    if log_check('ADMIN'):
        if request.method == "POST":
            conn,cursor = funt.Data().data_base_function()
            if request.form.get('action_type') == "EDIT":
                st_id = int(request.form.get('st_id'))
                st_name = request.form.get('st_name')
                st_father = request.form.get('st_father')
                st_mother = request.form.get('st_mother')
                st_dob = request.form.get('st_dob')
                st_mob = request.form.get('st_mob')
                st_add = request.form.get('st_add')
                cursor.execute('UPDATE STUDENT_DATA SET Name=?,Father=?,Mother=?,DOB=?,MOBILE=?,Address=? WHERE Adm_ID = ?',
                (st_name,st_father,st_mother,st_dob,st_mob,st_add,st_id))
                
            elif request.form.get('action_type') == "DELETE":
                d,t = funt.Functions().get_date_time()
                dest_id = int(request.form.get('dest_id'))
                _,Name,Father,Mother,Gender,CLASS,DOB,Address,MOBILE,Adhaar,PEN = cursor.execute('SELECT * FROM STUDENT_DATA WHERE Adm_ID = ?',(dest_id,)).fetchone()
                cursor.execute('INSERT INTO RESTORE_DATA VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(dest_id,"STUDENT",Name,Father,Mother,Gender,CLASS,DOB,Address,MOBILE,Adhaar,PEN,d,t))
                cursor.execute('DELETE FROM STUDENT_DATA WHERE Adm_ID = ?',(dest_id,))
                cursor.execute('DELETE FROM PASSWORDS WHERE LOG_TYPE = "STUDENT" AND USER_ID = ?',(dest_id,))
                cursor.execute('DELETE FROM BLOCK_USER WHERE USER_ID = ? AND USER_TYPE = "STUDENT";',(dest_id,))
                cursor.execute('DELETE FROM EXAM_DATA WHERE Adm_ID = ?',(dest_id,))
                cursor.execute('DELETE FROM LOG_HISTORY WHERE USER_TYPE = "STUDENT" AND USER_ID = ?',(dest_id,))

            funt.Data().data_base_function(conn)
        return render_template('admin/functions/st_del.html',code=cc.Details_Page().students())
    else:
        return redirect(url_for('logout'))

@app.route("/teacher_manual",methods=["GET","POST"])
def teacher_manual():
    if log_check('ADMIN'):
        if request.method == "POST":
            conn,cursor = funt.Data().data_base_function()
            if request.form.get('action_type') == "EDIT":
                t_id = int(request.form.get('t_id'))
                t_name = request.form.get('t_name')
                t_father = request.form.get('t_father')
                t_mother = request.form.get('t_mother')
                t_dob = request.form.get('t_dob')
                t_mob = request.form.get('t_mob')
                t_add = request.form.get('t_add')
                cursor.execute('UPDATE TEACHER_DATA SET Name=?,Father=?,Mother=?,DOB=?,MOBILE=?,Address=? WHERE ID = ?',
                (t_name,t_father,t_mother,t_dob,t_mob,t_add,t_id))

            elif request.form.get('action_type') == "DELETE":
                d,t = funt.Functions().get_date_time()
                det_id = int(request.form.get('det_id'))
                _,Name,Father,Mother,Gender,DOB,Address,MOBILE,Adhaar = cursor.execute('SELECT * FROM TEACHER_DATA WHERE ID = ?',(det_id,)).fetchone()
                cursor.execute('INSERT INTO RESTORE_DATA(ID,User_type,Name,Father,Mother,Gender,DOB,Address,MOBILE,Adhaar,DATE,TIME) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(det_id,"TEACHER",Name,Father,Mother,Gender,DOB,Address,MOBILE,Adhaar,d,t))
                cursor.execute('DELETE FROM TEACHER_DATA WHERE ID = ?',(det_id,))
                cursor.execute('DELETE FROM PASSWORDS WHERE LOG_TYPE = "TEACHER" AND USER_ID = ?',(det_id,))
                cursor.execute('DELETE FROM BLOCK_USER WHERE USER_ID = ? AND USER_TYPE = "TEACHER";',(det_id,))

            funt.Data().data_base_function(conn)
        return render_template('admin/functions/t_del.html',code=cc.Details_Page().teachers())
    else:
        return redirect(url_for('logout'))

@app.route('/DATA_RESTORER',methods=["GET","POST"])
def data_restorer():
    if log_check('ADMIN'):
        if request.method == "POST":
            conn,cursor = funt.Data().data_base_function()
            user_id = request.form.get('user_id')
            user_type = request.form.get('user_type')
            cursor.execute('SELECT * FROM RESTORE_DATA WHERE ID = ? AND User_type = ?',(user_id,user_type))
            row = cursor.fetchone()
            if row is None:
                c1,c2,c3 = cc.Details_Page().restore_data()
                return render_template('admin/functions/data_restorer.html',error="DATA NOT FOUND!!!",code1=c1,code2=c2,code3=c3)
            if user_type == "STUDENT":
                cursor.execute('INSERT INTO STUDENT_DATA(Adm_ID,Name,Father,Mother,Gender,CLASS,DOB,Address,MOBILE,Adhaar,PEN) VALUES(?,?,?,?,?,?,?,?,?,?,?);',
                (row[0],row[2],row[3],row[4],row[5],row[6],row[7],row[8],row[9],row[10],row[11]))
                cursor.execute('INSERT INTO PASSWORDS(LOG_TYPE,USER_ID,PASSWORD) VALUES(?,?,?)',('STUDENT',row[0],funt.Functions().crt_pwd("123456")))
            elif user_type == "TEACHER":
                cursor.execute('INSERT INTO TEACHER_DATA(ID,Name,Father,Mother,Gender,DOB,Address,MOBILE,Adhaar) VALUES(?,?,?,?,?,?,?,?,?);',
                (row[0],row[2],row[3],row[4],row[5],row[6],row[7],row[8],row[9]))
                cursor.execute('INSERT INTO PASSWORDS(LOG_TYPE,USER_ID,PASSWORD) VALUES(?,?,?)',('TEACHER',row[0],funt.Functions().crt_pwd("123456")))
            elif user_type == "ADMISSION_REQUEST":
                cursor.execute('UPDATE ADMISSION_REQUEST SET STATUS = "PENDING" WHERE SR = ?',(user_id,))
            cursor.execute('DELETE FROM RESTORE_DATA WHERE ID = ? AND user_type = ?',(user_id,user_type))
            funt.Data().data_base_function(conn)
        c1,c2,c3 = cc.Details_Page().restore_data()
        return render_template('admin/functions/data_restorer.html',code1=c1,code2=c2,code3=c3)
    else:
        return redirect(url_for('logout'))

@app.route('/online_class_manager',methods=["GET","POST"])
def online_class_manager():
    if log_check('ADMIN'):
        if request.method == "POST":
            re_type = request.form.get('stage')
            c_class = request.form.get('class')
            if re_type == "st1":
                return render_template('admin/functions/online_class_manager.html',code=cc.Online_classes().admin_code_online(c_class,0))
            else:
                li = ['MONDAY','TUESDAY','WEDNESDAY','THURSDAY','FRIDAY','SATURDAY']
                i = int(request.form.get('i'))
                conn,cursor = funt.Data().data_base_function()
                da = f'{str(request.form.get('d1_1')).strip()},{str(request.form.get('d1_2')).strip()},{str(request.form.get('d1_3')).strip()};'
                da += f'{str(request.form.get('d2_1')).strip()},{str(request.form.get('d2_2')).strip()},{str(request.form.get('d2_3')).strip()};'
                da += f'{str(request.form.get('d3_1')).strip()},{str(request.form.get('d3_2')).strip()},{str(request.form.get('d3_3')).strip()};'
                da += f'{str(request.form.get('d4_1')).strip()},{str(request.form.get('d4_2')).strip()},{str(request.form.get('d4_3')).strip()};'
                da += f'{str(request.form.get('d5_1')).strip()},{str(request.form.get('d5_2')).strip()},{str(request.form.get('d5_3')).strip()};'
                da += f'{str(request.form.get('d6_1')).strip()},{str(request.form.get('d6_2')).strip()},{str(request.form.get('d6_3')).strip()};'
                da += f'{str(request.form.get('d7_1')).strip()},{str(request.form.get('d7_2')).strip()},{str(request.form.get('d7_3')).strip()};'
                da += f'{str(request.form.get('d8_1')).strip()},{str(request.form.get('d8_2')).strip()},{str(request.form.get('d8_3')).strip()}'
                cursor.execute(f'UPDATE ONLINE_CLASSES_DATA SET {li[i-1]} = ? WHERE CLASS = ?',(da,c_class))
                funt.Data().data_base_function(conn)
                if i <= 5:
                    return render_template('admin/functions/online_class_manager.html',code=cc.Online_classes().admin_code_online(c_class,i))
                else:
                    return render_template('confirmation.html')
        return render_template('admin/functions/online_class_manager.html')
    else:
        return redirect(url_for('logout'))

@app.route('/online_class_holidays',methods=["GET","POST"])
def online_class_holidays():
    if log_check('ADMIN'):
        if request.method == "POST":
            conn,cursor = funt.Data().data_base_function()
            cursor.execute('SELECT REASON FROM HOLIDAYS WHERE DATE = ?',(request.form.get('date'),))
            reason = cursor.fetchone()
            if reason is None:
                cursor.execute('INSERT INTO HOLIDAYS(DATE,REASON) VALUES(?,?)',(request.form.get('date'),request.form.get('reason')))
            else:
                cursor.execute('UPDATE HOLIDAYS SET REASON = ? WHERE DATE = ?',(request.form.get('reason'),request.form.get('date')))
            funt.Data().data_base_function(conn)
            return render_template('confirmation.html')
        return render_template('admin/functions/online_class_holidays.html')
    else:
        return redirect(url_for('logout'))

@app.route('/export_data',methods=["GET","POST"])
def export_data():
    if log_check('ADMIN'):
        if request.method == "POST":
            exp_type = request.form.get('btn_type')
            file_data,filename  = cc.Export().Export_data_bridge(exp_type)
            file = funt.Functions().crt_pdf_html(file_data)
            return send_file(file,mimetype="application/pdf",as_attachment=True,download_name=filename)
        return render_template('admin/functions/export_data.html')
    else:
        return redirect(url_for('logout'))
    

@app.route('/fees_slip',methods=["GET","POST"])
def fees_slip():
    if log_check('ADMIN'):
        if request.method == "POST":
            conn,cursor = funt.Data().data_base_function()
            re_type = request.form.get('stage')
            st_id = request.form.get('st_id')
            cursor.execute('SELECT Name,Father,Mother,Class FROM STUDENT_DATA WHERE Adm_ID = ?;',(st_id,))
            row = cursor.fetchone()
            if row is None:
                return render_template('admin/functions/fees_slip.html',error="ID NOT FOUND!!!")
            st_name,st_father,st_mother,st_class = row########################
            with open('datasync.json',"r") as f:
                sync_data = json.load(f)
            sync_data_list = [int(item) for item in sync_data.keys() if item.isdigit()]
            fees_session = max(sync_data_list)
            cursor.execute('SELECT REST FROM FEES_DATA WHERE Adm_ID = ? AND SESSION = ? ORDER BY FEES_ID DESC;',(st_id,fees_session-1))
            data = cursor.fetchone()
            if data is None:
                fees = funt.Data().class_fees(st_class)
            else:
                fees = data[0][0]
                fees += funt.Data().class_fees(st_class)#########################
                # cursor.execute('SELECT REST FROM FEES_DATA WHERE Adm_ID = ?',(st_id,))
                # for row in cursor.fetchall():
                #     fees = row[0]

            if re_type == "st1":
                if fees == 0:
                    return render_template('admin/functions/fees_slip.html',code="NO FEES LEFT IN THIS SESSION!!!")
                else:
                    code=f'''<input type="text" name="stage" value="st2" hidden>
                    <input type="number" name="st_id" value="{st_id}" hidden>
                    <b>ENTER FEE AMOUNT <label>*</label> [LEFT FEES ({fees})]</b>
                    <input type="number" name="fees_amount" id="nor_input" min="1" max="{fees}" placeholder="ENTER FEES AMOUNT" required>
                    <button id="nor_btn">SAVE DATA</button>'''
                funt.Data().data_base_function(conn)
                return render_template('admin/functions/fees_slip.html',code=code,st_id=st_id,st_name=st_name,st_father=st_father,st_mother=st_mother,st_class=st_class)
            
            elif re_type == "st2":
                with open('datasync.json',"r") as f:
                    sync_data = json.load(f)
                sync_data_list = [int(item) for item in sync_data.keys() if item.isdigit()]
                fees_session = max(sync_data_list)
                fees_amount = int(request.form.get('fees_amount'))
                cursor.execute('SELECT FEES_ID FROM FEES_DATA;')
                li = cursor.fetchall()
                if len(li) == 0:
                    slip_no = 1
                else:
                    slip_no = max([int(item[0]) for item in li])
                # for item in cursor.fetchall():
                #     d = item[0]
                #     if d != 0:
                #         FEES_ID_LI.append(int(d))
                # FEES_ID = max(FEES_ID_LI)
                # cursor.execute('INSERT INTO FEES_DATA(FEES_ID,Adm_id,CURRENT_DEPOSIT,REST,SESSION) VALUES(?,?,?,?);',(FEES_ID,st_id,fees_amount,fees-fees_amount,fees_session))
                cursor.execute('INSERT INTO FEES_DATA VALUES(?,?,?,?);',(st_id,fees_amount,fees-fees_amount,fees_session))
                cc.Fees_slip().view_fees_slip(st_id,fees_amount,slip_no)
                code2=f'''<form action="/download_fees_slip" method="post"><input name="st_id" value="{st_id}" hidden><input name="slip_no" value="{slip_no}" hidden><input name="fees_amount" value="{fees_amount}" hidden><button id="nor_btn">DOWNLOAD FEES RECIEPT <i class="fa fa-download"></i></button></form>'''
                funt.Data().data_base_function(conn)
                return render_template('admin/functions/fees_slip.html',
                code="<script>alert('DATA SAVED SUCCESFULLY!!!');</script>",code2=code2,st_id=st_id,st_name=st_name,st_father=st_father,st_mother=st_mother,st_class=st_class)
        return render_template('admin/functions/fees_slip.html')
    else:
        return redirect(url_for('logout'))

@app.route('/block_user',methods=["GET","POST"])
def block_user():
    if log_check('ADMIN'):
        if request.method == "POST":
            conn,cursor = funt.Data().data_base_function()
            user_type = request.form.get('user_type')
            user_id = int(request.form.get('ID'))
            if user_type == "STUDENT":
                cursor.execute('SELECT Name FROM STUDENT_DATA WHERE Adm_ID = ?;',(user_id,))
            else:
                cursor.execute('SELECT Name FROM TEACHER_DATA WHERE ID = ?;',(user_id,))
            if cursor.fetchone() is None:
                return render_template('admin/functions/block_user.html',code="USER NOT FOUND[]")
            
            d,t = funt.Functions().get_date_time()
            action_type = request.form.get('action_type')
            cursor.execute('SELECT * FROM BLOCK_USER WHERE USER_ID = ? AND USER_TYPE = ?',(user_id,user_type))
            if action_type == "BLOCK":
                if cursor.fetchone() is None:
                    cursor.execute('INSERT INTO BLOCK_USER(USER_ID,USER_TYPE,DATE,TIME) VALUES(?,?,?,?);',(user_id,user_type,d,t))
                else:
                    funt.Data().data_base_function(conn)
                    return render_template('admin/functions/block_user.html',code="USER ALREADY BLOCK[]")
            else:
                if cursor.fetchone() is not None:
                    cursor.execute('DELETE FROM BLOCK_USER WHERE USER_ID = ? AND USER_TYPE = ?',(user_id,user_type))
                else:
                    funt.Data().data_base_function(conn)
                    return render_template('admin/functions/block_user.html',code="USER NOT BLOCK[]")
            funt.Data().data_base_function(conn)
            return render_template('admin/functions/block_user.html',code="DATA SAVED SUCCESSFULLY")
        return render_template('admin/functions/block_user.html')
    else:
        return redirect(url_for('logout'))

@app.route('/user_log_history',methods=["GET","POST"])
def user_log_history():
    if log_check('ADMIN'):
        if request.method == "POST":
            return render_template('admin/functions/user_log_history.html',code=cc.Log_History().user_log_history(request.form.get('USER_ID'),request.form.get('USER_TYPE')))
        return render_template('admin/functions/user_log_history.html')
    else:
        return redirect(url_for('logout'))

@app.route('/special_log',methods=["GET","POST"])
def special_log_function():
    if log_check('ADMIN'):
        if request.method == "POST":
            conn,cursor = funt.Data().data_base_function()
            log_type = request.form.get('type').upper()
            ID = int(request.form.get('ID'))
            if log_type == "STUDENT":
                cursor.execute('SELECT Adm_ID FROM STUDENT_DATA;')
                li = []
                for i in cursor.fetchall():
                    li.append(int(i[0]))
                conn.close()
                if ID in li:
                    session["user_id"] = ID
                    session["role"] = 'STUDENT'
                    session["name"] = '[[SAMLPE SPACE]][200]'
                    session["session_token"] = "ADMIN"
                    return redirect(url_for('dashboard'))
                else:
                    return render_template('admin/functions/special_log.html',code='STUDENT ADMISSION NUMBER IS WRONG.')
            else:
                cursor.execute('SELECT ID FROM TEACHER_DATA;')
                li = []
                for i in cursor.fetchall():
                    li.append(int(i[0]))
                funt.Data().data_base_function(conn)
                if ID in li:
                    session["user_id"] = ID
                    session["role"] = 'TEACHER'
                    session["name"] = '[[SAMLPE SPACE]][200]'
                    session["session_token"] = "ADMIN"
                    return redirect(url_for('dashboard'))
                else:
                    return render_template('admin/functions/special_log.html',code='TEACHER ID IS WRONG.')
        return render_template('admin/functions/special_log.html')
    else:
        return redirect(url_for('logout'))

@app.route('/sync_db_new_session',methods=["GET","POST"])
def sync_db_new_session():
    if log_check('ADMIN'):    
        if request.method == "POST":
            return render_template('admin/functions/sync_db_new_session.html',code=funt.Data_sync().data_sync(request.form.to_dict(flat=True)))
        d,_ = funt.Functions().get_date_time()
        my_date = str(d).strip()[:-3]
        with open('datasync.json','r') as f:
            data_sync = json.load(f)
        if str(funt.Functions().date_show_mon(int(my_date[:4]))) not in data_sync:
            if my_date[5:] == '04' or my_date[5:] == '05':
                return render_template('admin/functions/sync_db_new_session.html',code=cc.Data_Sync().data_sync())
            else:
                return render_template('admin/functions/sync_db_new_session.html',code='<h2>DATABASE SYNC PERIOD IS EXPIRED.</h2>')
        return render_template('admin/functions/sync_db_new_session.html',code=funt.Data_sync().data_sync_status_funt())
    else:
        return redirect(url_for('logout'))

@app.route('/close_app',methods=["GET","POST"])
def close_app():
    if log_check('ADMIN'):
        if 'universal_admin' in session:
            if session['universal_admin'] == True:
                if request.method == "POST":
                    if request.form.get('secret_key') == my_cryptography.log_pin_decypt('gAAAAABq0ItvKY7n7UiWxF_A2_0ymNlk9mzpiMKkC62_5MFwV3ZzftSLlEjf5Wmu_ujaNPffQ3_wd3xhN8iFh4kM-D9scJ7cl61U3YMX4vF7cBfuSragN-c='):
                        conn,cursor = funt.Data().data_base_function()
                        cursor.execute('SELECT * FROM STATUS_TABLE;')
                        d,t = funt.Functions().get_date_time()
                        if cursor.fetchone() is None:
                            cursor.execute('INSERT INTO STATUS_TABLE VALUES(?,?,?,?)',("CLOSE APP",f"{request.form.get('close_type')}",d,t))
                        else:
                            cursor.execute('UPDATE STATUS_TABLE SET DATA = ?,DATE = ?,TIME = ? WHERE TYPE = ?',(f"{request.form.get('close_type')}",d,t,"CLOSE APP"))
                        funt.Data().data_base_function(conn)
                        #save data in google drive
                        
                        
                        return render_template('confirmation.html')
                    else:
                        return render_template('admin/functions/close_app.html',code=cc.Close_app().code(),error='WRONG SECRET KEY!!!')
                return render_template('admin/functions/close_app.html',code=cc.Close_app().code())
        return redirect(url_for('dashboard'))
    else:
        return redirect(url_for('logout'))

#################only for download report card and fees slip
@app.route('/dwn_reportcard',methods=["GET","POST"])
def dwn_reportcard():
    if log_check('ADMIN'):
        report_card_data = cc.Report_card().view_report_card(request.form.get('st_id'),data_only=True)
        file = funt.Functions().crt_pdf_html(report_card_data)
        return send_file(file, as_attachment=True,download_name=f"Report_card_{request.form.get('st_id')}.pdf")
    else:
        return redirect(url_for('logout'))

@app.route('/download_fees_slip',methods=["GET","POST"])
def download_fees_slip():
    if log_check('ADMIN'):
        if request.method == "POST":
            fees_slip_data = cc.Fees_slip().view_fees_slip(request.form.get('st_id'),request.form.get('fees_amount'),request.form.get('slip_no'))###############
            file = funt.Functions().crt_pdf_html(fees_slip_data)
            return send_file(file, as_attachment=True,download_name=f"Fees_slip_{request.form.get('slip_no')}_{request.form.get('st_id')}.pdf")
        return redirect(url_for('dashboard'))
    else:
        return redirect(url_for('logout'))
#########################################

############ ADMISSION FORM CODE

@app.route("/DPSADMISSION_FORM")
def welcometoadmissionform():
    return render_template('other_pages/admission_form/adwelcomepage.html')

@app.route('/ADMISSION_FORM',methods=["POST","GET"])
def admission_form():
    session['role']="ADMISSION"
    return render_template('other_pages/admission_form/admissionform.html')

@app.route('/ADMISSION_PAYMENT',methods=["POST","GET"])
def payment():
    if session['role'] == 'ADMISSION':
        conn,cursor = funt.Functions().data_base_function()
        if 'ADMISSION' in temporary_data:
            cursor.execute('SELECT * FROM STUDENT_DATA WHERE ADHAAR = ?',(temporary_data['ADMISSION']['ST_ADHAAR'],))
            if cursor.fetchone() is not None:
                funt.Functions().data_base_function(conn)
                return render_template('other_pages/admission_form/admissionform.html',msg=f'<font style="color:red">YOUR ENTERED ADHAAR [{temporary_data['ADMISSION']['ST_ADHAAR']}] IS INVALID!!!</font>',ST_NAME=temporary_data['ADMISSION']['ST_NAME'],ST_FATHER=temporary_data['ADMISSION']['ST_FATHER'],ST_MOTHER=temporary_data['ADMISSION']['ST_MOTHER'],ST_GENDER=temporary_data['ADMISSION']['ST_GENDER'],ST_CLASS=temporary_data['ADMISSION']['ST_CLASS'],ST_DOB=temporary_data['ADMISSION']['ST_DOB'],ST_ADDRESS=temporary_data['ADMISSION']['ST_ADDRESS'],ST_MOBILE=temporary_data['ADMISSION']['ST_MOBILE'],ST_PEN=temporary_data['ADMISSION']['ST_PEN'],ST_EMAIL=temporary_data['ADMISSION']['ST_EMAIL'])
            cursor.execute('SELECT * FROM STUDENT_DATA WHERE PEN = ?',(request.form.get('ST_PEN'),))
            if cursor.fetchone() is not None:
                funt.Functions().data_base_function(conn)
                return render_template('other_pages/admission_form/admissionform.html',msg=f'<font style="color:red">YOUR ENTERED PEN NO. [{temporary_data['ADMISSION']['ST_PEN']}] IS INVALID!!!</font>',ST_NAME=temporary_data['ADMISSION']['ST_NAME'],ST_FATHER=temporary_data['ADMISSION']['ST_FATHER'],ST_MOTHER=temporary_data['ADMISSION']['ST_MOTHER'],ST_GENDER=temporary_data['ADMISSION']['ST_GENDER'],ST_CLASS=temporary_data['ADMISSION']['ST_CLASS'],ST_DOB=temporary_data['ADMISSION']['ST_DOB'],ST_ADDRESS=temporary_data['ADMISSION']['ST_ADDRESS'],ST_MOBILE=temporary_data['ADMISSION']['ST_MOBILE'],ST_ADHAAR=temporary_data['ADMISSION']['ST_ADHAAR'],ST_EMAIL=temporary_data['ADMISSION']['ST_EMAIL'])
            if request.form.get('stage') == "st1":
                temporary_data['ADMISSION']['TRANS_ID'] = request.form.get('TRANSACTION_ID')
                d,t = funt.Functions().get_date_time()
                cursor.execute('INSERT INTO ADMISSION_REQUEST(NAME,FATHER,MOTHER,GENDER,CLASS,DOB,ADDRESS,MOBILE,ADHAAR,EMAIL,PEN,TRANSACTION_ID,DATE,TIME,STATUS) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(temporary_data['ADMISSION']['ST_NAME'],temporary_data['ADMISSION']['ST_FATHER'],temporary_data['ADMISSION']['ST_MOTHER'],temporary_data['ADMISSION']['ST_GENDER'],temporary_data['ADMISSION']['ST_CLASS'],temporary_data['ADMISSION']['ST_DOB'],temporary_data['ADMISSION']['ST_ADDRESS'],temporary_data['ADMISSION']['ST_MOBILE'],temporary_data['ADMISSION']['ST_ADHAAR'],temporary_data['ADMISSION']['ST_EMAIL'],temporary_data['ADMISSION']['ST_PEN'],temporary_data['ADMISSION']['TRANS_ID'],d,t,"PENDING"))
                #send email to student
                cursor.execute('SELECT SR FROM ADMISSION_REQUEST WHERE ADHAAR = ? AND TRANSACTION_ID = ?',(temporary_data['ADMISSION']['ST_ADHAAR'],temporary_data['ADMISSION']['TRANS_ID']))
                sr = cursor.fetchone()[0]
                if not (funt.Functions().email_sender(temporary_data['ADMISSION']['ST_EMAIL'],'THANK FOR SENDING ADMISSION REQUEST',html_content=f'''
                <h1 style="color:red;text-align:center;">DIAMOND PUBLIC SCHOOL (D.P.S.)</h1>
                <h2 style="color:blue;text-align:center;">BADE MIYAN DARGAH ROAD, NEAR EX:- KAILASPATI TALKIES , JALESAR (ETAH)</h2>
                <h3style="color:green;text-align:center;">YOUR ADMISSION REQUEST HAS BEEN SENDED.<h3> 
                <h4>YOUR ADMISSION REQUEST SR NUMBER IS <font style="color:red;">{sr}</font>.</h4>
                <p style="font-size:12;">
                <code><b><i>NOTE :-</i> PLEASE KEEP THIS SR NUMBER SAVE.</b></code><br>
                REGARDS:-<br>
                DPS CS TEAM<br></p>''')):
                    funt.Functions().data_base_function(conn)
                    return render_template('other_pages/admission_form/admissionform.html',msg=f'<font style="color:red">YOUR ENTERED EMAIL [{temporary_data['ADMISSION']['ST_EMAIL']}] IS INVALID!!!</font>',ST_NAME=temporary_data['ADMISSION']['ST_NAME'],ST_FATHER=temporary_data['ADMISSION']['ST_FATHER'],ST_MOTHER=temporary_data['ADMISSION']['ST_MOTHER'],ST_GENDER=temporary_data['ADMISSION']['ST_GENDER'],ST_CLASS=temporary_data['ADMISSION']['ST_CLASS'],ST_DOB=temporary_data['ADMISSION']['ST_DOB'],ST_ADDRESS=temporary_data['ADMISSION']['ST_ADDRESS'],ST_MOBILE=temporary_data['ADMISSION']['ST_MOBILE'],ST_ADHAAR=temporary_data['ADMISSION']['ST_ADHAAR'],ST_PEN=temporary_data['ADMISSION']['ST_PEN'])
                temporary_data={}
                funt.Functions().data_base_function(conn)
                return redirect(url_for('welcometoadmissionform'))
            else:
                pass
        elif 'ADMISSION' not in temporary_data:
            temporary_data['ADMISSION'] = {
            "ST_NAME":request.form.get('ST_NAME').upper(),
            "ST_FATHER":request.form.get('ST_FATHER').upper(),
            "ST_MOTHER":request.form.get('ST_MOTHER').upper(),
            "ST_GENDER":request.form.get('ST_GENDER').upper(),
            "ST_CLASS":request.form.get('ST_CLASS'),
            "ST_DOB":request.form.get('ST_DOB'),
            "ST_ADDRESS":request.form.get('ST_ADDRESS').upper(),
            "ST_MOBILE":int(request.form.get('ST_MOBILE')),
            "ST_ADHAAR":int(request.form.get('ST_ADHAAR')),
            "ST_PEN":request.form.get('ST_PEN'),
            "ST_EMAIL":request.form.get('ST_EMAIL').lower()}
        funt.Functions().data_base_function(conn)
        if 'ADMISSION' in temporary_data:
            return render_template('other_pages/admission_form/payment.html',TRANS_ID=temporary_data['ADMISSION']['TRANS_ID'])
        return render_template('other_pages/admission_form/payment.html')
    else:
        return redirect(url_for('welcometoadmissionform'))

##ADMIN
@app.route("/admission_request_manual",methods=["POST","GET"])
def admission_request_manual():
    if log_check('ADMIN'):
        if request.method == "POST":
            conn,cursor = funt.Functions().data_base_function()
            if request.form.get('action_type') == "ACCEPT":
                cursor.execute('SELECT * FROM STUDENT_DATA WHERE Adm_ID = ?',(request.form.get('st_adm'),))
                if cursor.fetchone() is not None:
                    return render_template('admin/functions/admission_request.html',code=cc.Admission_request().admission_request(),msg="ADMISSION NO. ALREDAY TAKEN.")
                cursor.execute('SELECT * FROM ADMISSION_REQUEST WHERE SR = ?',(request.form.get('sr'),))
                _,name,father,mother,gender,cls,dob,address,mobile,adhaar,_,pen,_,d,t,_ = cursor.fetchone()
                cursor.execute('INSERT INTO STUDENT_DATA VALUES(?,?,?,?,?,?,?,?,?,?,?);',(request.form.get('st_adm'),name,father,mother,gender,cls,dob,address,mobile,adhaar,pen))
                cursor.execute('INSERT INTO PASSWORDS(LOG_TYPE,USER_ID,PASSWORD) VALUES(?,?,?)',('STUDENT',request.form.get('adm_no'),funt.Functions().crt_pwd(request.form.get('pwd'))))
                d,t = funt.Functions().get_date_time()
                cursor.execute('INSERT INTO LOG_HISTORY VALUES(?,?,?)',(request.form.get('adm_no'),'STUDENT',f'CREATED,{d},{t}'))

                #send email to student
                cursor.execute('SELECT EMAIL FROM STUDENT_DATA WHERE SR = ?',(request.form.get('sr'),))
                student_email = cursor.fetchone()
                funt.Functions().email_sender(student_email,'ADMISSION REQUEST ACCEPTED',html_content=f'''
                <h1 style="color:red;text-align:center;">DIAMOND PUBLIC SCHOOL (D.P.S.)</h1>
                <h2 style="color:blue;text-align:center;">BADE MIYAN DARGAH ROAD, NEAR EX:- KAILASPATI TALKIES , JALESAR (ETAH)</h2>
                <h3style="color:green;text-align:center;">CONGRATULATIONS!!!<br>
                YOUR ADMISSION REQUEST HAS BEEN ACCEPTED.</h3>
                <h4>YOUR ADMISSION NUMBER IS <font style="color:red;">{request.form.get("adm_no")}.</font><br>
                YOUR PASSWORD IS <font style="color:red;">{request.form.get("pwd")}.</font>.</h4>
                <code><b>LOGIN WITH THESE DETAILS.</b></code>
                <a href="https://dpsjalesar.onrender.com" target="_blank"><button style="color: white;background: blue;border-radius:50px;border: 3px solid green;width: 98%;margin:10px 10px;padding: 12px 20px;">LOGIN TO SCHOOL DASHBOARD</button></a>
                <b>REAGARDS:-</b><br>
                DPS CS TEAM<br>''')

                cursor.execute('UPDATE INTO ADMISSION_REQUEST SET STATUS = ? WHERE SR = ?',('ACCEPTED',request.form.get('sr')))
                funt.Functions().data_base_function(conn)
                return render_template('confirmation.html')
            
            elif request.form.get('action_type') == "REJECT":
                #send email to student
                cursor.execute('SELECT EMAIL FROM ADMISSION_REQUEST WHERE SR = ?',(request.form.get('sr'),))
                student_email = cursor.fetchone()
                funt.Functions().email_sender(student_email,'ADMISSION REQUEST REJECTED',html_content=f'''
                <h1 style="color:red;text-align:center;">DIAMOND PUBLIC SCHOOL (D.P.S.)</h1>
                <h2 style="color:blue;text-align:center;">BADE MIYAN DARGAH ROAD, NEAR EX:- KAILASPATI TALKIES , JALESAR (ETAH)</h2>
                <h4>YOUR ADMISSION REQUEST SR IS <font style="color:red;">{request.form.get('sr')}.</font><br>
                <code><b>NOTE:-</b> CONTACT ON MOBILE NO. +919897432207 & +918273998585.</code>
                DPS CS TEAM<br>''')
                cursor.execute('UPDATE ADMISSION_REQUEST SET STATUS = "REJECTED" WHERE SR = ?',(request.form.get('sr'),))
                funt.Functions().data_base_function(conn)
                return render_template('confirmation.html')
            else:
                funt.Functions().data_base_function(conn)
                return render_template('admin/functions/admission_request.html',code="SOMETHING WENT WRONG!!!")
        return render_template('admin/functions/admission_request.html',code=cc.Admission_request().admission_request())
    else:
        return redirect(url_for('logout'))


#OTHER PAGES FUNCTIONS
@app.route('/verify_report_card',methods=["GET","POST"])
def verify_report_card():
    code=''
    if request.method == "POST":
        encrypted_text = request.form.get('encrypted_text').replace('https://dpsjalesar.onrender.com/verify_report_card?encrypted_text=','')
        st_name = request.form.get('st_name')
        st_father = request.form.get('st_father')
        st_mother = request.form.get('st_mother')
        st_dob = request.form.get('st_dob')
        st_adm = request.form.get('st_adm')
        st_class = request.form.get('st_class')
        st_session = request.form.get('st_session')
        error = '''
        <fieldset>
       <div style="text-align:center;"><b style="color: rgb(255, 0, 0); font-size:200px;">&times;</b><h1><br>INVALID DATA!!!</h1></div>
       <ul style="text-align: left;">
        <b>FOR ANY ISSUE CONTACT ON</b>
        <li>MOBILE NO:- <a href="https://wa.me/9897432207" target="_blank">+919897432207</a> , <a href="https://wa.me/8273998585" target="_blank">+918273998585</a></li>
        <li>EMAIL:- <a target="_blank" href="mailto:dpsjalesar@gmail.com?subject=Any Error or Issue is caused in app.&body=Respected Development Team,\n\n">dpsjalesar@gmail.com</a></li>
       </ul>
        </fieldset>'''
        success = '''
    <fieldset>
       <div style="text-align:center;"><b style="color: green; font-size:200px;"><i class="fa fa-check"></i></b><h1><br>DATA AVAILABLE!!!</h1></div>
       <ul style="text-align: left;">
        <b>FOR ANY ISSUE CONTACT ON</b>
        <li>MOBILE NO:- <a href="https://wa.me/9897432207" target="_blank">+919897432207</a> , <a href="https://wa.me/8273998585" target="_blank">+918273998585</a></li>
        <li>EMAIL:- <a target="_blank" href="mailto:dpsjalesar@gmail.com?subject=Any Error or Issue is caused in app.&body=Respected Development Team,\n\n">dpsjalesar@gmail.com</a></li>
    </ul>
    </fieldset>
    '''
        try:
            encrypted_data = my_cryptography.report_data_decrypt(encrypted_text)
            input_data = f'''"{st_name},{st_father},{st_mother},{st_dob},{st_adm},{st_class},{st_session}"'''
            if input_data == encrypted_data:
                code = success
        except InvalidToken: 
            code = error
        return render_template('other_pages/report_card_check.html',status=code)
    encrypted_text = request.args.get('encrypted_text')
    if encrypted_text is not None:
        code = f'value="{encrypted_text}" disabled'
    return render_template('other_pages/report_card_check.html',code=code)


if __name__== "__main__":
    app.run(debug=True)

