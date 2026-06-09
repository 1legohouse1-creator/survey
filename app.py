import traceback
from flask import Flask, render_template, request, redirect, url_for, abort, send_file, session
import sqlite3
import json
from datetime import datetime
import os
import re
import pandas as pd
import io

app = Flask(__name__)
app.secret_key = os.environ.get("SURVEY_SECRET_KEY", "change-this-secret-key")
ADMIN_PASSWORD = os.environ.get("SURVEY_ADMIN_PASSWORD", "5485")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'safety.db')
app.url_map.strict_slashes = False

MASTER_UNITS = [
    ('응급실', '응급실', '응급실'), ('5A', '병동', '1동'), ('6A', '병동', '1동'), ('6B', '병동', '1동'), ('7A', '병동', '1동'), ('7B', '병동', '1동'), 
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
    ('외과 (2층)', '외래', '1동'), ('산부인과 (2층)', '외래', '1동'), ('호흡기내과 (1층)', '외래', '2동'), ('통증클리닉 (1층)', '외래', '2동'), 
    ('주사처치실 (1층)', '외래', '2동'), ('류마티스내과 (1층)', '외래', '2동'), 
    ('안과 (2층)', '외래', '3동'), ('이비인후과 (3층)', '외래', '3동'), ('구강악안면외과 (4층)', '외래', '3동'), 
    ('비뇨기과 (6층)', '외래', '3동'), ('피부과 (7층)', '외래', '3동'), ('소아청소년과 (1층)', '외래', '6동'), 
    ('순환기내과 (1층)', '외래', '7동'), ('심장혈관흉부외과 (2층)', '외래', '7동'), 
    ('핵의학과검사실 (1층)', '검사실', '1동'), ('CT실 (2층)', '검사실', '1동'), ('X-ray실 (2층)', '검사실', '1동'), 
    ('심전도실 (2층)', '검사실', '1동'), ('채혈실 (2층)', '검사실', '1동'), ('X-ray실 (6층)', '검사실', '1동'), ('X-ray실 (7층)', '검사실', '1동'), 
    ('폐기능검사실 (2층)', '검사실', '2동'), ('신경기능검사실 (2층)', '검사실', '2동'), ('기관지내시경실 (2층)', '검사실', '2동'), 
    ('MRI-접수 (1층)', '검사실', '3동'), ('MRI-검사실 (1층)', '검사실', '3동'), ('채혈실 (1층)', '검사실', '6동'), ('초음파실 (2층)', '검사실', '6동'), 
    ('X-ray실 (2층)', '검사실', '6동'), ('MRI실 (1층)', '검사실', '7동'), ('심장초음파실 (1층)', '검사실', '7동'), 
    ('심전도실 (1층)', '검사실', '7동'), ('초음파실 (1층)', '검사실', '7동'), ('채혈실 (2층)', '검사실', '7동'), ('X-ray실 (2층)', '검사실', '7동'), 
    ('소화기센터 (3층)', '검사실', '7동'), ('CT실 (1층)', '검사실', '8동'), ('X-ray실 (1층)', '검사실', '8동'), 
    ('원무과 (1층)', '기타', '1동'), ('의무기록창구 (1층)', '기타', '1동'), ('진료협력센터 (1층)', '기타', '1동'), ('원무과 (2층)', '기타', '1동'), 
    ('원무과 (1층)', '기타', '3동'), ('낮병동 (5층)', '기타', '3동'), ('외래약국 (1층)', '기타', '6동'), ('원무과 (1층)', '기타', '6동'), 
    ('의무기록창구 (1층)', '기타', '6동'), ('입퇴원라운지 (1층)', '기타', '6동'), ('재활발달센터 (2층)', '기타', '6동'), 
    ('원무과 (1층)', '기타', '7동'), ('신장센터 (7층)', '기타', '7동'), ('원무과 (1층)', '기타', '8동'), ('재활치료실 (2층)', '기타', '8동')
]

UNIT_TO_DEPT_MAP = {u[0]: u[1] for u in MASTER_UNITS}
DEPT_ORDER = { "병동": 1, "중환자실": 2, "외래": 3, "검사실": 4, "기타": 5, "응급실": 0 }


def unit_sort_key(unit_name):
    m = re.match(r'^(\d+)([A-Za-z가-힣]*)$', unit_name.strip())
    if m:
        number = int(m.group(1))
        suffix = m.group(2)
        return (0, number, suffix)

    m2 = re.match(r'^(\d+)동\s*(\d+)층', unit_name.strip())
    if m2:
        dong = int(m2.group(1))
        floor = int(m2.group(2))
        return (1, dong, floor, unit_name)

    return (9, unit_name)



def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS surveys (id INTEGER PRIMARY KEY AUTOINCREMENT, v_name TEXT, dept_cat TEXT, building TEXT, unit TEXT, job_cat TEXT, job_sub TEXT, emp_name TEXT, timing_cat TEXT, timing_detail TEXT, procedure_name TEXT, is_name_ok TEXT, is_id_ok TEXT, obs_method TEXT, note TEXT, feedback TEXT, created_at DATETIME)')
        conn.execute('CREATE TABLE IF NOT EXISTS volunteers (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, assigned_unit TEXT)')
        conn.execute('CREATE TABLE IF NOT EXISTS quotas (unit_name TEXT, parent_dept TEXT, building TEXT, target_count INTEGER DEFAULT 10, is_emergency INTEGER DEFAULT 0, PRIMARY KEY (unit_name, building))')
        conn.executemany('INSERT OR IGNORE INTO quotas (unit_name, parent_dept, building) VALUES (?, ?, ?)', MASTER_UNITS)

PROTECTED_PATHS = [
    "/survey/admin_panel",
    "/survey/download_excel",
    "/survey/edit_record",
    "/survey/add_v",
    "/survey/manage_master_unit",
    "/survey/delete_master_unit",
    "/survey/update_all_quotas",
    "/survey/remove_unit",
    "/survey/del_v",
    "/survey/delete_record",
]

@app.before_request
def protect_admin_pages():
    path = request.path

    if path in ["/survey/admin_login", "/survey/admin_logout"]:
        return None

    if any(path.startswith(p) for p in PROTECTED_PATHS):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login", next=path))

    return None


@app.route("/survey/admin_login", methods=["GET", "POST"])
def admin_login():
    error = ""

    if request.method == "POST":
        password = request.form.get("password", "")

        if password == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            next_url = request.args.get("next") or url_for("admin_panel")
            return redirect(next_url)
        else:
            error = "비밀번호가 올바르지 않습니다."

    return f"""
    <!DOCTYPE html>
    <html lang="ko">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>관리자 로그인</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    </head>
    <body class="bg-light d-flex align-items-center justify-content-center" style="height:100vh;">
        <div class="card shadow p-4" style="width: 100%; max-width: 400px; border-radius: 18px;">
            <h3 class="text-center fw-bold mb-4">관리자 로그인</h3>
            {"<div class='alert alert-danger'>" + error + "</div>" if error else ""}
            <form method="POST">
                <label class="form-label fw-bold">관리자 비밀번호</label>
                <input type="password" name="password" class="form-control form-control-lg mb-3" required autofocus>
                <button type="submit" class="btn btn-primary btn-lg w-100">로그인</button>
            </form>
            <div class="text-center mt-3">
                <a href="/survey" class="text-muted small">설문 화면으로 돌아가기</a>
            </div>
        </div>
    </body>
    </html>
    """


@app.route("/survey/admin_logout")
def admin_logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for("admin_login"))


@app.route('/')
def index():
    return redirect(url_for('survey_page'))

@app.route('/survey')
def survey_page():
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            volunteers = conn.execute('SELECT name, assigned_unit FROM volunteers ORDER BY name').fetchall()
            stats = conn.execute('SELECT building, unit, COUNT(*) as cnt FROM surveys GROUP BY building, unit').fetchall()
            stats_map = {}
            for r in stats:
                b, u = (r['building'] or "").strip(), r['unit'].strip()
                if b: stats_map[f"{b}|{u}"] = r['cnt']
                stats_map[u] = stats_map.get(u, 0) + r['cnt']
        v_mapping = {}
        for v in volunteers:
            raw_units = [u.strip() for u in v['assigned_unit'].split(',')] if v['assigned_unit'] else []
            display_units = []
            for item in raw_units:
                count = stats_map.get(item, 0)
                if count == 0 and '|' in item: count = stats_map.get(item.split('|', 1)[1], 0)
                if '|' in item: bldg, u_name = item.split('|', 1)
                else: u_name = item; bldg = next((m[2] for m in MASTER_UNITS if m[0] == item), "")
                display_units.append(f"{bldg} {u_name} (현재 {count}건)".strip())
            v_mapping[v['name']] = sorted(display_units)
        return render_template('survey.html', volunteers=[v['name'] for v in volunteers], v_mapping=json.dumps(v_mapping))
    except Exception: return f"<pre>{traceback.format_exc()}</pre>"

@app.route('/survey/survey_submit', methods=['POST'])
def survey_submit():
    try:
        f = request.form
        raw_unit = f.get('unit', '')
        clean_unit = re.sub(r'\s*\(현재 \d+건\)\s*$', '', raw_unit).strip()
        bldg, unt = clean_unit.split(' ', 1) if ' ' in clean_unit else ("", clean_unit)
        
        data = (
            f.get('v_name'), UNIT_TO_DEPT_MAP.get(unt, '기타'), bldg, unt,
            f.get('job_cat'), f.get('job_sub'), f.get('emp_name'),
            f.get('timing_cat'), f.get('timing_detail', ''), f.get('procedure_name', ''),
            f.get('is_name_ok'), f.get('is_id_ok'), f.get('obs_method'),
            f.get('note', ''), f.get('feedback', ''), datetime.now()
        )
        
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute('INSERT INTO surveys (v_name, dept_cat, building, unit, job_cat, job_sub, emp_name, timing_cat, timing_detail, procedure_name, is_name_ok, is_id_ok, obs_method, note, feedback, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', data)
        return render_template('success.html', v_name=f.get('v_name'))
    except Exception: return f"<pre>{traceback.format_exc()}</pre>"

@app.route('/survey/admin_panel')
def admin_panel():
    try:
        page = request.args.get('page', 1, type=int)
        search = request.args.get('search', '').strip()
        per_page = 50
        offset = (page - 1) * per_page
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            is_ok_sql = "( (is_name_ok='시행' OR is_name_ok='무의식') AND (is_id_ok='시행' OR is_id_ok='PDA') )"
            search_query = f" WHERE (v_name LIKE ? OR unit LIKE ? OR building LIKE ? OR emp_name LIKE ? OR procedure_name LIKE ? OR job_cat LIKE ? OR job_sub LIKE ? OR timing_cat LIKE ?)" if search else ""
            params = [f"%{search}%"] * 8 if search else []

            total_count = conn.execute(f'SELECT COUNT(*) FROM surveys{search_query}', params).fetchone()[0]
            real_total = conn.execute('SELECT COUNT(*) FROM surveys').fetchone()[0]
            compliance_rate = round((conn.execute(f"SELECT COUNT(*) FROM surveys WHERE {is_ok_sql}").fetchone()[0]/real_total*100), 1) if real_total > 0 else 0
            
            quotas_data = conn.execute('SELECT unit_name, building, target_count, is_emergency FROM quotas').fetchall()
            v_rows = conn.execute('SELECT id, name, assigned_unit FROM volunteers ORDER BY name').fetchall()
            v_stats = []
            v_unit_stats = {}
            for row in v_rows:
                d = dict(row)
                assigned_raw = [u.strip() for u in d['assigned_unit'].split(',')] if d['assigned_unit'] else []
                total_target = 0
                display_list = []
                for item in assigned_raw:
                    u_name = item.split('|', 1)[1] if '|' in item else item
                    bldg = item.split('|', 1)[0] if '|' in item else next((m[2] for m in MASTER_UNITS if m[0] == u_name), "미상")
                    display_list.append(f"{bldg}|{u_name}")
                    target = conn.execute('SELECT target_count FROM quotas WHERE unit_name=? AND building=?', (u_name, bldg)).fetchone()
                    total_target += target[0] if target else 0
                    u_stat = conn.execute(f"SELECT COUNT(*), SUM(CASE WHEN {is_ok_sql} THEN 1 ELSE 0 END) FROM surveys WHERE v_name=? AND unit=? AND building=?", (d['name'], u_name, bldg)).fetchone()
                    v_unit_stats[f"{d['name']}_{bldg}|{u_name}"] = {"cnt": u_stat[0], "ok_cnt": u_stat[1] or 0}

                d.update({'assigned_list': display_list, 'total_target': total_target, 
                          'total': conn.execute('SELECT COUNT(*) FROM surveys WHERE v_name=?', (d['name'],)).fetchone()[0],
                          'success_total': conn.execute(f'SELECT COUNT(*) FROM surveys WHERE v_name=? AND {is_ok_sql}', (d['name'],)).fetchone()[0]})
                v_stats.append(d)

            u_rows = conn.execute(f"SELECT q.*, COUNT(s.id) as current_count, SUM(CASE WHEN {is_ok_sql} THEN 1 ELSE 0 END) as success_count FROM quotas q LEFT JOIN surveys s ON q.unit_name=s.unit AND q.building=s.building GROUP BY q.building, q.unit_name").fetchall()
            u_list = sorted(
                [dict(r) for r in u_rows],
                key=lambda x: (
                    x['building'],
                    DEPT_ORDER.get(x['parent_dept'], 99),
                    unit_sort_key(x['unit_name'])
                )
            )

                        # 부서별 위험도 탭용 데이터
            risk_units = []
            risk_summary = {
                "below_1": 0,
                "between_1_2": 0,
                "between_2_3": 0,
                "above_3": 0,
                "low_sample": 0
            }

            for u in u_list:
                current_count = u['current_count'] or 0
                success_count = u['success_count'] or 0
                target_count = u['target_count'] or 0

                compliance_pct = round((success_count / current_count * 100), 1) if current_count > 0 else 0.0
                target_pct = round((current_count / target_count * 100), 1) if target_count > 0 else 0.0

                risk_units.append({
                    **u,
                    "current_count": current_count,
                    "success_count": success_count,
                    "target_count": target_count,
                    "compliance_pct": compliance_pct,
                    "target_pct": target_pct
                })

            # 기본 정렬: 준수율 낮은 순 → 표본 많은 순
            risk_units.sort(key=lambda x: (x['compliance_pct'], -x['current_count'], x['building'], x['unit_name']))


            timing_stats = {}
            t_rows = conn.execute(f"SELECT timing_cat, job_sub, COUNT(*) as cnt, SUM(CASE WHEN {is_ok_sql} THEN 1 ELSE 0 END) as ok_cnt FROM surveys GROUP BY timing_cat, job_sub").fetchall()
            for r in t_rows:
                t_cat = r['timing_cat'] or "기타"; stat = timing_stats.setdefault(t_cat, {"total_n": 0, "total_ok": 0, "jobs": {}})
                stat["total_n"] += r['cnt']; stat["total_ok"] += r['ok_cnt']; stat["jobs"][r['job_sub'] or "미지정"] = {"total": r['cnt'], "ok": r['ok_cnt']}

            doc_stats = {"total_n": 0, "total_ok": 0, "dept": {}, "unit": {}, "timing": {}}
            d_rows = conn.execute(f"SELECT dept_cat, unit, timing_cat, job_sub, COUNT(*) as cnt, SUM(CASE WHEN {is_ok_sql} THEN 1 ELSE 0 END) as ok_cnt FROM surveys WHERE job_cat='의사직' GROUP BY dept_cat, unit, timing_cat, job_sub").fetchall()
            for r in d_rows:
                doc_stats["total_n"] += r['cnt']; doc_stats["total_ok"] += r['ok_cnt']
                for key in ["dept", "unit", "timing"]:
                    val = r[f"{key}_cat" if key != "unit" else "unit"] or "기타"
                    s = doc_stats[key].setdefault(val, {"total": 0, "ok": 0, "jobs": {}})
                    s["total"] += r['cnt']; s["ok"] += r['ok_cnt']; s["jobs"].setdefault(r['job_sub'], {"total": 0, "ok": 0})["total"] += r['cnt']; s["jobs"][r['job_sub']]["ok"] += r['ok_cnt']

            nurse_stats = {"total_n": 0, "total_ok": 0, "dept": {}, "unit": {}, "timing": {}}
            n_rows = conn.execute(f"SELECT dept_cat, unit, timing_cat, COUNT(*) as cnt, SUM(CASE WHEN {is_ok_sql} THEN 1 ELSE 0 END) as ok_cnt FROM surveys WHERE job_cat='간호직' GROUP BY dept_cat, unit, timing_cat").fetchall()
            for r in n_rows:
                nurse_stats["total_n"] += r['cnt']; nurse_stats["total_ok"] += r['ok_cnt']
                for key in ["dept", "unit", "timing"]:
                    val = r[f"{key}_cat" if key != "unit" else "unit"] or "기타"
                    s = nurse_stats[key].setdefault(val, {"total": 0, "ok": 0})
                    s["total"] += r['cnt']; s["ok"] += r['ok_cnt']

            all_surveys_rows = conn.execute(f'SELECT *, {is_ok_sql} as is_compliant FROM surveys{search_query} ORDER BY created_at DESC LIMIT ? OFFSET ?', params + [per_page, offset]).fetchall()
            def get_stat_list(col):
                rows = conn.execute(f"SELECT {col}, COUNT(*), SUM(CASE WHEN {is_ok_sql} THEN 1 ELSE 0 END) FROM surveys GROUP BY {col}").fetchall()
                return [{'label': r[0] or '미입력', 'total': r[1], 'ok': r[2], 'rate': round(r[2]/r[1]*100,1) if r[1]>0 else 0} for r in rows]

            hierarchy_rows = conn.execute(f"SELECT dept_cat, building, unit, job_cat, emp_name, v_name, COUNT(*) as cnt, SUM(CASE WHEN {is_ok_sql} THEN 1 ELSE 0 END) as ok_cnt FROM surveys GROUP BY dept_cat, building, unit, job_cat, emp_name, v_name").fetchall()
            nested_stats = {}
            for r in hierarchy_rows:
                d_label = r['dept_cat'] or UNIT_TO_DEPT_MAP.get(r['unit'], '기타')
                u_label = f"{r['building']} {r['unit']}".strip()
                s = nested_stats.setdefault(d_label, {"units": {}, "total_n": 0, "total_ok": 0})
                u = s["units"].setdefault(u_label, {"jobs": {}, "over_observed": [], "volunteers": set()})
                s["total_n"] += r['cnt']; s["total_ok"] += r['ok_cnt']; u["volunteers"].add(r['v_name'])
                j = u["jobs"].setdefault(r['job_cat'], {"total": 0, "ok": 0})
                j["total"] += r['cnt']; j["ok"] += r['ok_cnt']
                if r['cnt'] >= 5: u["over_observed"].append({"name": r['emp_name'], "job": r['job_cat'], "count": r['cnt']})

            # ✅ JS에 보낼 json_units에 is_emergency 정보를 1/0 정수로 변환하여 확실하게 저장
            dynamic_units = []
            for m in MASTER_UNITS:
                is_emer = next((r['is_emergency'] for r in quotas_data if r['unit_name']==m[0] and r['building']==m[2]), 0)
                dynamic_units.append({'unit': m[0], 'root': m[1], 'building': m[2], 'is_emergency': int(is_emer or 0)})
            for q in quotas_data:
                if not any(m[0] == q['unit_name'] and m[2] == q['building'] for m in MASTER_UNITS):
                    parent = conn.execute('SELECT parent_dept FROM quotas WHERE unit_name=? AND building=?', (q['unit_name'], q['building'])).fetchone()[0]
                    dynamic_units.append({'unit': q['unit_name'], 'root': parent, 'building': q['building'], 'is_emergency': int(q['is_emergency'] or 0)})

            return render_template(
                'admin.html',
                v_stats=v_stats,
                units=u_list,
                risk_units=risk_units,
                all_surveys=[dict(s) for s in all_surveys_rows],
                current_page=page,
                total_pages=(total_count + per_page - 1) // per_page,
                search_keyword=search,
                table_total=total_count,
                json_units=dynamic_units,
                dept_comp=get_stat_list('dept_cat'),
                job_comp=get_stat_list('job_cat'),
                time_comp=get_stat_list('timing_cat'),
                nested_stats=nested_stats,
                timing_stats=timing_stats,
                doc_stats=doc_stats,
                nurse_stats=nurse_stats,
                v_unit_stats=v_unit_stats,
                quotas_map={f"{r['unit_name']}_{r['building']}": r['target_count'] for r in quotas_data},
                total=real_total,
                rate=compliance_rate
            )
            
            
    except Exception: return f"<pre>{traceback.format_exc()}</pre>"

@app.route('/survey/edit_record', methods=['POST'])
def edit_record():
    try:
        f = request.form
        rid = f.get('id')
        unit_val = f.get('unit')
        bldg, unit = unit_val.split('|') if '|' in unit_val else ("", unit_val)
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute('''
                UPDATE surveys 
                SET v_name=?, building=?, unit=?, dept_cat=?, emp_name=?, procedure_name=?, 
                    job_cat=?, job_sub=?, timing_cat=?, is_name_ok=?, is_id_ok=?, 
                    obs_method=?, note=?, feedback=? 
                WHERE id=?
            ''', (f.get('v_name'), bldg, unit, UNIT_TO_DEPT_MAP.get(unit, '기타'), 
                  f.get('emp_name'), f.get('procedure_name'), f.get('job_cat'), f.get('job_sub'), 
                  f.get('timing_cat'), f.get('is_name_ok'), f.get('is_id_ok'), 
                  f.get('obs_method'), f.get('note'), f.get('feedback'), rid))
        return redirect(url_for('admin_panel', page=f.get('page', 1), search=f.get('search', '')) + "#review")
    except Exception: return f"<pre>{traceback.format_exc()}</pre>"

@app.route('/survey/add_v', methods=['POST'])
def add_v():
    name = request.form.get('name')
    new_units = request.form.getlist('unit')
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute('SELECT assigned_unit FROM volunteers WHERE name = ?', (name,)).fetchone()
        if row:
            existing = [u.strip() for u in (row[0] or "").split(',') if u.strip()]
            combined = ",".join(list(set(existing + new_units)))
            conn.execute('UPDATE volunteers SET assigned_unit = ? WHERE name = ?', (combined, name))
        else:
            conn.execute('INSERT INTO volunteers (name, assigned_unit) VALUES (?, ?)', (name, ",".join(new_units)))
    return redirect(url_for('admin_panel') + "#settings")

@app.route('/survey/manage_master_unit', methods=['POST'])
def manage_master_unit():
    bldg = request.form.get('building')
    cat = request.form.get('category')
    unit = request.form.get('unit_name')
    target = request.form.get('target_count', 10)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute('INSERT OR REPLACE INTO quotas (unit_name, parent_dept, building, target_count, is_emergency) VALUES (?, ?, ?, ?, 1)', (unit, cat, bldg, target))
    return redirect(url_for('admin_panel') + "#settings")

@app.route('/survey/sync_master_units', methods=['POST'])
def sync_master_units():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        # 현재 quotas에 저장된 목표수 / 비상 여부 보존
        existing_rows = conn.execute(
            'SELECT unit_name, building, target_count, is_emergency FROM quotas'
        ).fetchall()

        existing_map = {
            (r['unit_name'], r['building']): {
                'target_count': r['target_count'],
                'is_emergency': r['is_emergency']
            }
            for r in existing_rows
        }

        # quotas 전체 비우기
        conn.execute('DELETE FROM quotas')

        # app.py의 MASTER_UNITS 기준으로 다시 채우기
        for unit_name, parent_dept, building in MASTER_UNITS:
            saved = existing_map.get((unit_name, building), {})
            target_count = saved.get('target_count', 10)
            is_emergency = saved.get('is_emergency', 0)

            conn.execute(
                '''
                INSERT INTO quotas (unit_name, parent_dept, building, target_count, is_emergency)
                VALUES (?, ?, ?, ?, ?)
                ''',
                (unit_name, parent_dept, building, target_count, is_emergency)
            )

        # MASTER_UNITS에 없는 기존 "비상 부서"는 유지하고 싶으면 아래 블록 유지
        # 유지하기 싫으면 이 블록은 지워도 됨
        for (unit_name, building), saved in existing_map.items():
            if not any(m[0] == unit_name and m[2] == building for m in MASTER_UNITS):
                # 기존 quotas에서 is_emergency=1 이었던 사용자 추가 부서만 유지
                if saved.get('is_emergency', 0) == 1:
                    parent = conn.execute(
                        'SELECT parent_dept FROM quotas WHERE unit_name=? AND building=?',
                        (unit_name, building)
                    ).fetchone()
                    # 이미 quotas를 비운 상태라 parent는 없으므로 기존 MASTER_UNITS에 없는 경우는
                    # 일단 "기타"로 저장하지 말고 생략하는 편이 더 안전
                    pass

        # volunteers.assigned_unit에서 없는 유닛 제거
        valid_units = {f"{b}|{u}" for u, _, b in MASTER_UNITS}
        volunteers = conn.execute('SELECT id, assigned_unit FROM volunteers').fetchall()

        for v in volunteers:
            assigned = [x.strip() for x in (v['assigned_unit'] or '').split(',') if x.strip()]
            cleaned = [x for x in assigned if x in valid_units]
            conn.execute(
                'UPDATE volunteers SET assigned_unit=? WHERE id=?',
                (",".join(cleaned), v['id'])
            )

    return redirect(url_for('admin_panel') + "#settings")


@app.route('/survey/reset_surveys_and_assignments', methods=['POST'])
def reset_surveys_and_assignments():
    password = request.form.get('confirm_password', '')

    if password != ADMIN_PASSWORD:
        return "<script>alert('비밀번호가 올바르지 않습니다.'); window.location.href='/survey/admin_panel#settings';</script>"

    with sqlite3.connect(DB_PATH) as conn:
        # 응답 전체 삭제
        conn.execute('DELETE FROM surveys')

        # 봉사자 배정 초기화 (이름 목록은 유지)
        conn.execute('UPDATE volunteers SET assigned_unit = ""')

    return "<script>alert('응답과 봉사자 배정이 초기화되었습니다.'); window.location.href='/survey/admin_panel#settings';</script>"


@app.route('/survey/delete_master_unit')
def delete_master_unit():
    unit = request.args.get('unit')
    bldg = request.args.get('bldg')
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute('DELETE FROM quotas WHERE unit_name=? AND building=?', (unit, bldg))
    return redirect(url_for('admin_panel') + "#settings")

@app.route('/survey/update_all_quotas', methods=['POST'])
def update_all_quotas():
    u_names, bldgs, counts = request.form.getlist('unit_names[]'), request.form.getlist('buildings[]'), request.form.getlist('target_counts[]')
    with sqlite3.connect(DB_PATH) as conn:
        for u, b, c in zip(u_names, bldgs, counts): conn.execute('UPDATE quotas SET target_count = ? WHERE unit_name = ? AND building = ?', (c, u, b))
    return redirect(url_for('admin_panel') + "#settings")

@app.route('/survey/remove_unit', methods=['POST'])
def remove_unit():
    v_name = request.form.get('v_name')
    unit_val = request.form.get('unit_name')
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute('SELECT assigned_unit FROM volunteers WHERE name = ?', (v_name,)).fetchone()
        if row:
            units = [u.strip() for u in (row[0] or "").split(',') if u.strip()]
            new_list = [u for u in units if u != unit_val]
            conn.execute('UPDATE volunteers SET assigned_unit = ? WHERE name = ?', (",".join(new_list), v_name))
    return "OK", 200

@app.route('/survey/del_v/<int:id>')
def del_v(id):
    with sqlite3.connect(DB_PATH) as conn: conn.execute('DELETE FROM volunteers WHERE id=?', (id,))
    return redirect(url_for('admin_panel') + "#settings")

@app.route('/survey/delete_record/<int:id>')
def delete_record(id):
    with sqlite3.connect(DB_PATH) as conn: conn.execute('DELETE FROM surveys WHERE id=?', (id,))
    return redirect(url_for('admin_panel', page=request.args.get('page', 1), search=request.args.get('search', '')) + "#review")

@app.route('/survey/download_excel')
def download_excel():
    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql_query("SELECT * FROM surveys ORDER BY created_at DESC", conn)
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer: df.to_excel(writer, index=False)
        output.seek(0)
        return send_file(output, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', as_attachment=True, download_name=f'Safety_Data_{datetime.now().strftime("%Y%m%d")}.xlsx')

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=8001)