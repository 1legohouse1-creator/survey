import traceback
from flask import Flask, render_template, request, redirect, url_for, abort
import sqlite3
import json
from datetime import datetime
import os

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'safety.db')
app.url_map.strict_slashes = False

# [원본 유닛 리스트 유지]
MASTER_UNITS = [
    ('응급실', '응급실', '응급실'), ('5A', '병동', '1동'), ('6A', '병동', '1동'), ('7A', '병동', '1동'), ('7B', '병동', '1동'), 
    ('8A', '병동', '1동'), ('8B', '병동', '1동'), ('9A', '병동', '1동'), ('9B', '병동', '1동'), ('10A', '병동', '1동'), 
    ('10B', '병동', '1동'), ('11A', '병동', '1동'), ('11B', '병동', '1동'), ('2동 5층 (분만실)', '병동', '2동'), 
    ('6동 6층', '병동', '6동'), ('7동 8층', '병동', '7동'), ('8동 6층', '병동', '8동'), ('8동 7층', '병동', '8동'), 
    ('8동 8층', '병동', '8동'), ('8동 9층', '병동', '8동'), ('8동 11층(응급)', '병동', '8동'), ('8동 11층', '병동', '8동'), 
    ('8동 12층(외상)', '병동', '8동'), ('8동 12층(심내재활)', '병동', '8동'), ('NSICU (신경외과)', '중환자실', '1동'), 
    ('MICU (내과)', '중환자실', '1동'), ('SICU (외과)', '중환자실', '1동'), ('NICU (신생아)', '중환자실', '6동'), 
    ('PICU (소아)', '중환자실', '6동'), ('CCICU (심혈관)', '중환자실', '8동'), ('EICU (응급)', '중환자실', '8동'), 
    ('TSICU (외상)', '중환자실', '8동'), ('NBICU (뇌혈관센터)', '중환자실', '8동'), ('SUICU (뇌졸중집중치료실)', '중환자실', '8동'),
    ('가정의학과 (1층)', '외래', '1동'), ('신경과 (1층)', '외래', '1동'), ('신경외과 (1층)', '외래', '1동'), 
    ('직업환경의학과 (1층)', '외래', '1동'), ('재활의학과 (1층)', '외래', '1동'), ('정형외과 (1층)', '외래', '1동'), 
    ('성형외과 (1층)', '외래', '1동'), ('내분비내사내과 (2층)', '외래', '1동'), ('감염내과 (2층)', '외래', '1동'), 
    ('신장내과 (2층)', '외래', '1동'), ('소화기내과 (2층)', '외래', '1동'), ('알레르기내과 (2층)', '외래', '1동'),
    ('외과 (2층)', '외래', '1동'), ('산부인과 (2층)', '외래', '1동'), ('주사처치실 (1층)', '외래', '2동'), 
    ('안과 (2층)', '외래', '3동'), ('이비인후과 (3층)', '외래', '3동'), ('구강악안면외과 (4층)', '외래', '3동'),
    ('비뇨기과 (6층)', '외래', '3동'), ('피부과 (7층)', '외래', '3동'), ('소아청소년과 (1층)', '외래', '6동'),
    ('순환기내과 (1층)', '외래', '7동'), ('심장혈관흉부외과 (2층)', '외래', '7동'), ('호흡기내과 (1층)', '외래', '별관'),
    ('핵의학과검사실 (1층)', '검사실', '1동'), ('CT실 (2층)', '검사실', '1동'), ('X-ray실 (2층)', '검사실', '1동'), 
    ('심전도실 (2층)', '검사실', '1동'), ('채혈실 (2층)', '검사실', '1동'), ('폐기능검사실 (2층)', '검사실', '2동'), 
    ('신경기능검사실 (2층)', '검사실', '2동'), ('기관지내시경실 (2층)', '검사실', '2동'), ('MRI-접수 (1층)', '검사실', '3동'), 
    ('MRI-검사실 (1층)', '검사실', '3동'), ('채혈실 (1층)', '검사실', '6동'), ('초음파실 (2층)', '검사실', '6동'), 
    ('X-ray실 (2층) ', '검사실', '6동'), ('MRI실 (1층)', '검사실', '7동'), ('심장초음파실 (1층)', '검사실', '7동'), 
    ('심전도실 (1층)', '검사실', '7동'), ('초음파실 (1층)', '검사실', '7동'), ('채혈실 (2층) ', '검사실', '7동'), 
    ('소화기센터 (3층)', '검사실', '7동'), ('CT실 (1층)', '검사실', '8동'), ('X-ray실 (1층)', '검사실', '8동'),
    ('원무과 (1층)', '기타', '1동'), ('의무기록창구 (1층)', '기타', '1동'), ('진료협력센터 (1층)', '기타', '1동'), ('원무과 (2층)', '기타', '1동'),
    ('원무과 (1층) ', '기타', '3동'), ('낮병동 (5층)', '기타', '3동'), ('외래약국 (1층)', '기타', '6동'), ('원무과 (1층)  ', '기타', '6동'),
    ('의무기록창구 (1층) ', '기타', '6동'), ('입퇴원라운지 (1층)', '기타', '6동'), ('재활발달센터 (2층)', '기타', '6동'),
    ('원무과 (1층)   ', '기타', '7동'), ('신장센터 (7층)', '기타', '7동'), ('원무과 (1층)    ', '기타', '8동'), ('재활치료실 (2층)', '기타', '8동')
]

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS surveys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            v_name TEXT, dept_cat TEXT, building TEXT, unit TEXT,
            job_cat TEXT, job_sub TEXT, emp_name TEXT,
            timing_cat TEXT, timing_detail TEXT, procedure_name TEXT,
            is_name_ok TEXT, is_id_ok TEXT, obs_method TEXT,
            note TEXT, feedback TEXT, created_at DATETIME
        )''')
        conn.execute('''CREATE TABLE IF NOT EXISTS volunteers (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, assigned_unit TEXT
        )''')
        conn.execute('''CREATE TABLE IF NOT EXISTS quotas (
            unit_name TEXT PRIMARY KEY, parent_dept TEXT, building TEXT, target_count INTEGER DEFAULT 10
        )''')
        conn.executemany('INSERT OR IGNORE INTO quotas (unit_name, parent_dept, building) VALUES (?, ?, ?)', MASTER_UNITS)

# [수정] 메인 페이지 (/) : 아무것도 띄우지 않음 (404 처리)
@app.route('/')
def index():
    abort(404)

# [수정] /survey 경로 : 여기서 확실하게 설문 페이지(HTML)를 렌더링
@app.route('/survey')
@app.route('/survey/')
def survey_page():
    with sqlite3.connect(DB_PATH) as conn:
        volunteers = conn.execute('SELECT name, assigned_unit FROM volunteers ORDER BY name').fetchall()
    v_list = [f"{v[0]} ({v[1]})" if v[1] else v[0] for v in volunteers]
    return render_template('survey.html', volunteers=v_list)

# [수정] 관리자 페이지
@app.route('/survey/admin_panel')
@app.route('/survey/admin_panel/')
def admin_panel():
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            is_ok = "( (is_name_ok='시행' OR is_name_ok='무의식') AND (is_id_ok='시행' OR is_id_ok='PDA') )"
            
            total_count = conn.execute('SELECT COUNT(*) FROM surveys').fetchone()[0]
            compliance_rate = round((conn.execute(f"SELECT COUNT(*) FROM surveys WHERE {is_ok}").fetchone()[0]/total_count*100), 1) if total_count > 0 else 0
            
            v_rows = conn.execute('''
                SELECT v.id, v.name, v.assigned_unit, COUNT(s.id) as total,
                       (SELECT COUNT(*) FROM quotas WHERE unit_name IN (SELECT assigned_unit FROM volunteers WHERE name = v.name)) as unit_count
                FROM volunteers v LEFT JOIN surveys s ON s.v_name LIKE v.name || '%'
                GROUP BY v.name ORDER BY total DESC
            ''').fetchall()
            v_stats = [dict(row) for row in v_rows]

            u_rows = conn.execute(f'''
                SELECT q.building, q.unit_name, q.target_count, COUNT(s.id) as current_count,
                       ROUND(SUM(CASE WHEN {is_ok} THEN 1.0 ELSE 0 END) / COUNT(s.id) * 100, 1) as rate
                FROM quotas q LEFT JOIN surveys s ON q.unit_name = s.unit
                GROUP BY q.unit_name ORDER BY q.building, q.unit_name
            ''').fetchall()
            units_data = [dict(r) for r in u_rows]

            def get_stat_list(col):
                rows = conn.execute(f"SELECT {col} as label, COUNT(*) as t, SUM(CASE WHEN {is_ok} THEN 1 ELSE 0 END) as ok FROM surveys GROUP BY {col}").fetchall()
                return [{'label': (r[0] if r[0] else '미입력'), 'total': r[1], 'ok': r[2], 'rate': round(r[2]/r[1]*100,1) if r[1]>0 else 0} for r in rows]
            
            def get_fail_list(col):
                rows = conn.execute(f'''
                    SELECT {col} as label,
                           SUM(CASE WHEN (is_name_ok NOT IN ('시행','무의식')) AND (is_id_ok IN ('시행','PDA')) THEN 1 ELSE 0 END) as name_f,
                           SUM(CASE WHEN (is_name_ok IN ('시행','무의식')) AND (is_id_ok NOT IN ('시행','PDA')) THEN 1 ELSE 0 END) as id_f,
                           SUM(CASE WHEN (is_name_ok NOT IN ('시행','무의식')) AND (is_id_ok NOT IN ('시행','PDA')) THEN 1 ELSE 0 END) as both_f
                    FROM surveys WHERE NOT {is_ok} GROUP BY {col}
                ''').fetchall()
                return [{'label': (r[0] if r[0] else '미입력'), 'name_f': r[1], 'id_f': r[2], 'both_f': r[3], 'total_f': r[1]+r[2]+r[3]} for r in rows]

            json_units = [{'unit': u[0], 'root': u[1], 'building': u[2]} for u in MASTER_UNITS]

        return render_template('admin.html', total=total_count, rate=compliance_rate, v_stats=v_stats, units=units_data, 
                               json_units=json_units, dept_comp=get_stat_list('dept_cat'), job_comp=get_stat_list('job_cat'), 
                               time_comp=get_stat_list('timing_cat'), dept_fail=get_fail_list('dept_cat'), job_fail=get_fail_list('job_cat'),
                               time_fail=get_fail_list('timing_cat'), alerts=[])
    except Exception:
        return f"<pre>{traceback.format_exc()}</pre>"

@app.route('/survey_submit', methods=['POST'])
def survey_submit():
    data = (
        request.form.get('v_name'), request.form.get('dept_cat'),
        request.form.get('building', ''), request.form.get('unit', ''),
        request.form.get('job_cat'), request.form.get('job_sub'),
        request.form.get('emp_name'), request.form.get('timing_cat'),
        request.form.get('timing_detail', ''), request.form.get('procedure_name', ''),
        request.form.get('is_name_ok'), request.form.get('is_id_ok'),
        request.form.get('obs_method'), request.form.get('note', ''),
        request.form.get('feedback', ''), datetime.now()
    )
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute('INSERT INTO surveys (v_name, dept_cat, building, unit, job_cat, job_sub, emp_name, timing_cat, timing_detail, procedure_name, is_name_ok, is_id_ok, obs_method, note, feedback, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', data)
    # 제출 후 다시 설문 페이지(/survey)로 돌아감
    return "<h3>제출 완료!</h3><a href='/survey'>추가 입력하기</a>"

@app.route('/add_v', methods=['POST'])
def add_v():
    units = request.form.getlist('unit')
    unit_str = ",".join(units)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute('INSERT OR IGNORE INTO volunteers (name, assigned_unit) VALUES (?, ?)', (request.form.get('name'), unit_str))
    return redirect(url_for('admin_panel'))

@app.route('/del_v/<int:id>')
def del_v(id):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute('DELETE FROM volunteers WHERE id=?', (id,))
    return redirect(url_for('admin_panel'))

@app.route('/update_quota', methods=['POST'])
def update_quota():
    u_name = request.form.get('unit_name')
    count = request.form.get('target_count')
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute('UPDATE quotas SET target_count = ? WHERE unit_name = ?', (count, u_name))
    return redirect(url_for('admin_panel'))

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=8001)