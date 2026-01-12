import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, time, date, timedelta
import os
import hashlib

# --- 1. CONFIGURATION & CSS ---
st.set_page_config(page_title="Life OS", page_icon="🌿", layout="wide", initial_sidebar_state="expanded")

# Enhanced CSS
st.markdown("""
<style>
    /* Global Settings */
    .block-container {padding-top: 1rem; padding-bottom: 3rem;}
    
    /* Card Styling */
    .metric-card {
        background-color: #ffffff;
        border: 1px solid #e0e0e0;
        border-radius: 12px;
        padding: 20px;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0,0,0,0.04);
        transition: transform 0.2s ease-in-out;
        margin-bottom: 10px;
    }
    
    .metric-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 10px 15px rgba(0,0,0,0.1);
        border-color: #4CAF50;
    }
    
    .metric-value {
        font-size: 1.8rem;
        font-weight: 700;
        color: #2c3e50;
        margin: 5px 0;
    }
    
    .metric-label {
        font-size: 0.9rem;
        color: #7f8c8d;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }

    .metric-unit {
        font-size: 0.8rem;
        color: #bdc3c7;
    }
    
    /* Hide Streamlit Main Menu and Footer only, KEEP HEADER VISIBLE for Sidebar Toggle */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# --- 2. AUTHENTICATION SYSTEM ---
USERS_FILE = 'users_db.csv'

def make_hashes(password):
    return hashlib.sha256(str.encode(password)).hexdigest()

def check_hashes(password, hashed_text):
    if make_hashes(password) == hashed_text:
        return True
    return False

def create_user_db():
    required_columns = ['username', 'name', 'password', 'recovery_pin', 'join_date']
    if not os.path.exists(USERS_FILE):
        df = pd.DataFrame(columns=required_columns)
        df.to_csv(USERS_FILE, index=False)
    else:
        try:
            df = pd.read_csv(USERS_FILE)
            changed = False
            if 'email' in df.columns and 'username' not in df.columns:
                df.rename(columns={'email': 'username'}, inplace=True)
                changed = True
            for col in required_columns:
                if col not in df.columns:
                    df[col] = '0000' if col == 'recovery_pin' else ''
                    changed = True
            if changed:
                df.to_csv(USERS_FILE, index=False)
        except Exception:
            pass

def add_user(username, name, password, recovery_pin):
    create_user_db()
    df = pd.read_csv(USERS_FILE)
    if username in df['username'].values:
        return False
    new_user = pd.DataFrame([{
        'username': username, 'name': name,
        'password': make_hashes(password), 'recovery_pin': make_hashes(recovery_pin), 
        'join_date': str(date.today())
    }])
    df = pd.concat([df, new_user], ignore_index=True)
    df.to_csv(USERS_FILE, index=False)
    return True

def login_user(username, password):
    create_user_db()
    df = pd.read_csv(USERS_FILE)
    hashed_pswd = make_hashes(password)
    user = df[df['username'] == username]
    if not user.empty:
        if user.iloc[0]['password'] == hashed_pswd:
            return user.iloc[0]['name']
    return None

def reset_password(username, recovery_pin, new_password):
    df = pd.read_csv(USERS_FILE)
    hashed_pin = make_hashes(recovery_pin)
    mask = (df['username'] == username) & (df['recovery_pin'] == hashed_pin)
    if df[mask].shape[0] > 0:
        df.loc[mask, 'password'] = make_hashes(new_password)
        df.to_csv(USERS_FILE, index=False)
        return True
    return False

def update_password_authenticated(username, old_password, new_password):
    df = pd.read_csv(USERS_FILE)
    hashed_old = make_hashes(old_password)
    mask = (df['username'] == username) & (df['password'] == hashed_old)
    if df[mask].shape[0] > 0:
        df.loc[mask, 'password'] = make_hashes(new_password)
        df.to_csv(USERS_FILE, index=False)
        return True
    return False

# --- 3. DATA LOGIC ---
def get_user_data_file(username):
    safe_username = "".join(x for x in username if x.isalnum())
    return f"activity_data_{safe_username}.csv"

def load_data(username):
    filename = get_user_data_file(username)
    default_columns = [
        "Date", "Day_Type", "Bed_Time", "Wake_Time", "Sleep_Hours", 
        "Study_Hours", "Classes_Attended", "Screen_Time", "Mood", "Energy_Level",
        "Water_Liters", "Gym_Done", "Breakfast_Done", "Eat_Clean", 
        "Skin_Care", "Read_Book", "Plan_Tomorrow", "No_PMO", "No_Vices", "Made_Bed",
        "Journal_Entry", "Daily_Score"
    ]
    if not os.path.exists(filename):
        return pd.DataFrame(columns=default_columns)
    try:
        df = pd.read_csv(filename)
        for col in default_columns:
            if col not in df.columns:
                df[col] = 0 if "Hours" not in col else 0.0
                if col == "Journal_Entry": df[col] = ""
        return df
    except Exception:
        return pd.DataFrame(columns=default_columns)

def save_data(df, username):
    filename = get_user_data_file(username)
    df.to_csv(filename, index=False)

def calculate_duration(bed_time, wake_time):
    dummy_date = date.today()
    start = datetime.combine(dummy_date, bed_time)
    end = datetime.combine(dummy_date, wake_time)
    if end < start:
        end += timedelta(days=1)
    diff = end - start
    return round(diff.total_seconds() / 3600, 2)

def calculate_daily_score(data):
    score = 0
    score += min(data['Study_Hours'] * 8, 30) 
    score += 5 if data['Plan_Tomorrow'] else 0
    score += min(data['Sleep_Hours'] * 4, 20) 
    score += 5 if data['Gym_Done'] else 0
    score += 5 if data['Breakfast_Done'] else 0
    score += 5 if data['Skin_Care'] else 0
    score += 10 if data['No_PMO'] else 0
    score += 5 if data['No_Vices'] else 0
    score += 5 if data['Read_Book'] else 0
    score += 5 if data['Made_Bed'] else 0
    score += 5 if data['Eat_Clean'] >= 4 else 0
    score -= (data['Screen_Time'] * 3)
    return max(0, min(score, 100))

# --- 4. SESSION MANAGEMENT ---
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'username' not in st.session_state:
    st.session_state.username = ''
if 'name' not in st.session_state:
    st.session_state.name = ''

def main_app():
    # --- LOAD DATA ---
    df = load_data(st.session_state.username)
    
    # --- SIDEBAR: ENTRY FORM ---
    with st.sidebar:
        st.title("📝 Daily Log")
        
        with st.form("entry_form"):
            st.subheader("📅 Context")
            c_d1, c_d2 = st.columns(2)
            with c_d1: date_input = st.date_input("Date", date.today())
            with c_d2: day_type = st.selectbox("Day Type", ["Weekday", "Weekend", "Holiday", "Exam"])
            
            st.markdown("---")
            st.subheader("🌙 Sleep & Recovery")
            c1, c2 = st.columns(2)
            with c1: 
                bed_time = st.time_input("Bed Time", time(23, 00))
            with c2: 
                wake_time = st.time_input("Wake Up Time", time(7, 00))
            
            st.markdown("---")
            st.subheader("🚀 Productivity")
            c3, c4 = st.columns(2)
            with c3:
                study_h = st.number_input("Deep Study (Hrs)", 0.0, 16.0, 2.0, 0.5)
                plan_tmrw = st.checkbox("📅 Plan Tomorrow")
            with c4:
                classes = st.number_input("Classes Attended", 0, 10, 0)
                read_book = st.checkbox("📖 Read Book")

            st.markdown("---")
            st.subheader("🍎 Health & Wellness")
            c5, c6 = st.columns(2)
            with c5:
                water = st.number_input("Water (Liters)", 0.0, 5.0, 2.5, 0.5)
                gym = st.checkbox("💪 Gym / Workout")
                breakfast = st.checkbox("🍳 Ate Breakfast")
            with c6:
                eat_clean = st.slider("Diet Quality (1-5)", 1, 5, 3)
                skin_care = st.checkbox("✨ Skin Care")
                made_bed = st.checkbox("🛏️ Made Bed")

            st.markdown("---")
            st.subheader("🧠 Mental & Digital")
            c7, c8 = st.columns(2)
            with c7:
                screen_h = st.number_input("Screen Time (Hrs)", 0.0, 15.0, 2.0, 0.5)
                no_pmo = st.checkbox("🔥 No PMO")
            with c8:
                mood = st.select_slider("Mood", ["😫", "😕", "😐", "🙂", "🤩"], value="😐")
                no_vices = st.checkbox("🚫 No Vices")
            
            st.markdown("---")
            st.subheader("📔 Journal")
            journal_txt = st.text_area("Daily Notes / Reflection", height=100)
            
            submitted = st.form_submit_button("💾 Save Entry", type="primary")

            if submitted:
                # Calculate sleep
                calc_sleep = calculate_duration(bed_time, wake_time)
                mood_map = {"😫": 1, "😕": 2, "😐": 3, "🙂": 4, "🤩": 5}
                
                entry = {
                    "Date": pd.to_datetime(date_input),
                    "Day_Type": day_type,
                    "Bed_Time": str(bed_time), "Wake_Time": str(wake_time), "Sleep_Hours": calc_sleep,
                    "Study_Hours": study_h, "Classes_Attended": classes,
                    "Screen_Time": screen_h, "Mood": mood_map[mood], "Energy_Level": 5,
                    "Water_Liters": water, "Gym_Done": gym,
                    "Breakfast_Done": breakfast, "Eat_Clean": eat_clean,
                    "Skin_Care": skin_care, "Read_Book": read_book, "Plan_Tomorrow": plan_tmrw,
                    "No_PMO": no_pmo, "No_Vices": no_vices, "Made_Bed": made_bed,
                    "Journal_Entry": journal_txt
                }
                entry["Daily_Score"] = calculate_daily_score(entry)
                
                # Update logic
                df['Date'] = pd.to_datetime(df['Date'])
                df = df[df['Date'].dt.date != date_input]
                
                new_df = pd.DataFrame([entry])
                df = pd.concat([df, new_df], ignore_index=True)
                save_data(df, st.session_state.username)
                st.toast("Entry Saved Successfully!")
                st.rerun()

    # --- SIDEBAR: SETTINGS (BOTTOM) ---
    with st.sidebar:
        st.divider()
        st.caption(f"User: **{st.session_state.name}**")
        with st.expander("⚙️ Settings"):
            with st.form("pass_change"):
                cur_p = st.text_input("Current", type="password")
                new_p = st.text_input("New", type="password")
                if st.form_submit_button("Update Password"):
                    if update_password_authenticated(st.session_state.username, cur_p, new_p):
                        st.success("Updated!")
                    else:
                        st.error("Invalid")
        
        if st.button("Log Out", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.username = ''
            st.rerun()

    # --- DASHBOARD CONTENT ---
    st.title(f"Hi, {st.session_state.name} 👋")
    
    if df.empty:
        st.info("👈 **Start here!** Use the sidebar to log your first day.")
        st.caption("*(If the sidebar is hidden, click the arrow '>' at the top-left of the screen)*")
    else:
        df['Date'] = pd.to_datetime(df['Date'])
        df = df.sort_values(by="Date", ascending=False)
        
        # Selector
        available_dates = df['Date'].dt.date.unique()
        sel_date = st.selectbox("📅 View Stats For:", available_dates)
        
        if not df[df['Date'].dt.date == sel_date].empty:
            day_data = df[df['Date'].dt.date == sel_date].iloc[0]
        else:
            day_data = df.iloc[0]

        # Metrics
        cols = st.columns(4)
        m_list = [
            ("Daily Score", int(day_data['Daily_Score']), "Points"),
            ("Study Hours", day_data['Study_Hours'], "Hours"),
            ("Sleep", day_data['Sleep_Hours'], "Hours"),
            ("Screen Time", day_data['Screen_Time'], "Hours")
        ]
        
        for i, (l, v, u) in enumerate(m_list):
            with cols[i]:
                st.markdown(f"""
                <div class='metric-card'>
                    <div class='metric-label'>{l}</div>
                    <div class='metric-value'>{v}</div>
                    <div class='metric-unit'>{u}</div>
                </div>
                """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Habit Strip
        st.subheader("🔥 Habits (Last 7 Days)")
        h_cols = ['No_PMO', 'Read_Book', 'Skin_Care', 'Plan_Tomorrow', 'No_Vices', 'Breakfast_Done']
        h_icons = {'No_PMO': '🛡️', 'Read_Book': '📖', 'Skin_Care': '✨', 'Plan_Tomorrow': '📅', 'No_Vices': '🚫', 'Breakfast_Done': '🍳'}
        
        trend_df = df.sort_values(by="Date").tail(7)
        hc = st.columns(len(h_cols))
        for i, col in enumerate(h_cols):
            with hc[i]:
                val = int(trend_df[col].mean()*100)
                st.metric(f"{h_icons[col]} {col.replace('_',' ')}", f"{val}%")

        st.markdown("---")
        
        # Charts
        t1, t2, t3 = st.tabs(["📈 Analysis", "🔍 Insights", "📔 Journal"])
        full_df = df.sort_values(by="Date")
        
        with t1:
            cs, cg = st.columns([1,4])
            with cs: ctype = st.radio("Visualize:", ["Study vs Screen", "Sleep", "Discipline", "Diet"])
            with cg:
                if ctype == "Study vs Screen":
                    fig = go.Figure()
                    fig.add_trace(go.Bar(x=full_df['Date'], y=full_df['Study_Hours'], name='Study', marker_color='#4CAF50'))
                    fig.add_trace(go.Scatter(x=full_df['Date'], y=full_df['Screen_Time'], name='Screen', line=dict(color='#FF5252', width=3)))
                    fig.update_layout(height=350, margin=dict(l=20,r=20,t=30,b=20), legend=dict(orientation="h", y=1.1))
                    st.plotly_chart(fig, use_container_width=True)
                elif ctype == "Sleep":
                    fig = px.bar(full_df, x='Date', y='Sleep_Hours', title="Sleep Duration")
                    fig.add_hline(y=7, line_dash="dot", annotation_text="Goal 7h")
                    fig.update_layout(height=350)
                    st.plotly_chart(fig, use_container_width=True)
                elif ctype == "Discipline":
                    z = full_df[['No_PMO', 'No_Vices', 'Plan_Tomorrow']].transpose().values
                    fig = px.imshow(z, x=full_df['Date'], y=['No PMO', 'No Vices', 'Plan Tmrw'], color_continuous_scale='Greens')
                    fig.update_layout(height=350)
                    st.plotly_chart(fig, use_container_width=True)
                elif ctype == "Diet":
                    fig = px.scatter(full_df, x="Eat_Clean", y="Energy_Level", size="Water_Liters", color="Mood")
                    fig.update_layout(height=350)
                    st.plotly_chart(fig, use_container_width=True)

        with t2:
            c1, c2 = st.columns(2)
            with c1: 
                st.caption("Mood Distribution")
                mc = full_df['Mood'].value_counts()
                mood_map = {"😫": 1, "😕": 2, "😐": 3, "🙂": 4, "🤩": 5}
                rev_mood = {v: k for k, v in mood_map.items()}
                mc.index = mc.index.map(rev_mood)
                st.plotly_chart(px.pie(values=mc.values, names=mc.index, hole=0.5, color_discrete_sequence=px.colors.sequential.RdBu), use_container_width=True)
            
            with c2:
                st.caption("Weekly Focus")
                full_df['Day'] = full_df['Date'].dt.day_name()
                day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
                dp = full_df.groupby('Day')['Study_Hours'].mean().reindex(day_order).reset_index()
                st.plotly_chart(px.bar(dp, x='Day', y='Study_Hours', color='Study_Hours', color_continuous_scale='Greens'), use_container_width=True)
            
            st.caption("Correlations")
            corr = full_df[['Daily_Score', 'Screen_Time', 'Sleep_Hours', 'Mood']].corr()
            st.plotly_chart(px.imshow(corr, text_auto=".1f", color_continuous_scale='RdBu_r', height=300), use_container_width=True)

        with t3:
            search = st.text_input("Search Journal...", "")
            for i, row in full_df.sort_values(by="Date", ascending=False).iterrows():
                if row['Journal_Entry'] and search.lower() in str(row['Journal_Entry']).lower():
                    with st.expander(f"{row['Date'].strftime('%b %d')} • Score {int(row['Daily_Score'])}"):
                        st.write(row['Journal_Entry'])

# --- 5. LOGIN PAGE ---
def login_page():
    st.title("Student Life OS 🌿")
    st.markdown("### Your personal dashboard for productivity and health.")
    
    tab1, tab2, tab3 = st.tabs(["Login", "Sign Up", "Forgot Password"])
    
    with tab1:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Login", type="primary")
            if submit:
                name = login_user(username, password)
                if name:
                    st.session_state.logged_in = True
                    st.session_state.username = username
                    st.session_state.name = name
                    st.rerun()
                else:
                    st.error("Incorrect Username or Password")
    
    with tab2:
        with st.form("signup_form"):
            new_user = st.text_input("Choose Username")
            new_name = st.text_input("Your Name")
            new_pass = st.text_input("Choose Password", type="password")
            recovery_pin = st.text_input("Recovery Pin (4-digits)", max_chars=4)
            submit = st.form_submit_button("Sign Up")
            if submit:
                if len(recovery_pin) < 4:
                    st.error("Pin must be 4 digits.")
                elif add_user(new_user, new_name, new_pass, recovery_pin):
                    st.success("Account created! Please log in.")
                else:
                    st.error("Username taken.")

    with tab3:
        with st.form("reset_form"):
            reset_user = st.text_input("Username")
            reset_pin = st.text_input("Recovery Pin", max_chars=4)
            new_password = st.text_input("New Password", type="password")
            if st.form_submit_button("Reset Password"):
                if reset_password(reset_user, reset_pin, new_password):
                    st.success("Password reset! Login now.")
                else:
                    st.error("Invalid Username or Pin.")

# --- 6. MAIN CONTROL ---
if st.session_state.logged_in:
    main_app()
else:
    login_page()