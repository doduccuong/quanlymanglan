import streamlit as st
import pandas as pd
from sqlalchemy import create_engine, text
import urllib
import plotly.express as px
import plotly.graph_objects as go
import time
from datetime import datetime

# --- 1. CẤU HÌNH KẾT NỐI SQL ---
SQL_CONFIG = {
    'server': '14.241.96.116,4133',
    'database': 'NetworkInventory',
    'user': 'sa',
    'password': '123456'
}

@st.cache_resource
def get_engine():
    try:
        params = urllib.parse.quote_plus(
            f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SQL_CONFIG['server']};DATABASE={SQL_CONFIG['database']};UID={SQL_CONFIG['user']};PWD={SQL_CONFIG['password']}")
        return create_engine(f"mssql+pyodbc:///?odbc_connect={params}", pool_pre_ping=True)
    except: return None

engine = get_engine()

# --- 2. HÀM LẤY CẤU HÌNH AN TOÀN ---
def get_config():
    default = {'T_Limit': 80, 'R_Limit': 90, 'D_Limit': 90, 'T_Token': '', 'T_ID': '', 'G_User': '', 'G_Pass': '', 'G_Recv': ''}
    try:
        df_c = pd.read_sql("SELECT TOP 1 * FROM AppConfig WHERE ID = 1", engine)
        if not df_c.empty:
            return df_c.iloc[0].to_dict()
        return default
    except: return default

# --- 3. GIAO DIỆN & CSS (GIẢM KÍCH THƯỚC 1.5 LẦN) ---
st.set_page_config(page_title="Commander v5.5 | Optimized", layout="wide")

st.markdown("""
    <style>
    html, body, [class*="st-"] { font-size: 18px !important; }
    [data-testid="stSidebar"] .stMarkdown p, [data-testid="stSidebar"] label { font-size: 20px !important; font-weight: bold; }
    [data-testid="stMetricValue"] { font-size: 45px !important; font-weight: 900 !important; color: #1E88E5 !important; }
    [data-testid="stMetricLabel"] { font-size: 18px !important; }
    .stDataFrame div[data-testid="stTable"] div { font-size: 18px !important; }
    h1 { font-size: 38px !important; }
    h2 { font-size: 30px !important; }
    </style>
    """, unsafe_allow_html=True)

conf = get_config()

with st.sidebar:
    st.title("🛡️ COMMANDER")
    menu = st.radio("MENU", ["🏠 Dashboard", "📦 Phần mềm", "📜 Nhật ký", "⚙️ Cài đặt"])
    st.divider()
    st.info("Cập nhật tự động: 2 phút/lần")

# --- 4. XỬ LÝ DỮ LIỆU ---
try:
    if menu == "🏠 Dashboard":
        df = pd.read_sql("SELECT * FROM Computers", engine)
        if not df.empty:
            # Tiền xử lý dữ liệu
            df['CPU_Temp'] = pd.to_numeric(df['CPU_Temp'], errors='coerce').fillna(0)
            df['RAM_Usage_Pct'] = pd.to_numeric(df['RAM_Usage_Pct'], errors='coerce').fillna(0)
            df['Disk_Usage_Pct'] = round((pd.to_numeric(df['Disk_Used_GB'], errors='coerce').fillna(0) /
                                          pd.to_numeric(df['Disk_Total_GB'], errors='coerce').replace(0, 1)) * 100, 1)
            df['LastUpdate'] = pd.to_datetime(df['LastUpdate'], errors='coerce')
            df['Status'] = df['LastUpdate'].apply(lambda x: "🟢 Online" if pd.notnull(x) and (datetime.now() - x).total_seconds() < 900 else "🔴 Offline")

            # Ghim cột và đưa Status lên đầu
            fixed_cols = ['Status', 'ComputerName', 'IPAddress']
            df = df[fixed_cols + [c for c in df.columns if c not in fixed_cols]]

            st.header("🖥️ GIÁM SÁT HỆ THỐNG")
            m1, m2, m3, m4, m5 = st.columns(5)
            m1.metric("Tổng máy", len(df))
            m2.metric("🟢 Online", len(df[df['Status'] == "🟢 Online"]))
            m3.metric("🔴 Offline", len(df[df['Status'] == "🔴 Offline"]))
            m4.metric("🌡️ CPU Cao", len(df[df['CPU_Temp'] > conf['T_Limit']]))
            m5.metric("💾 Đầy Disk", len(df[df['Disk_Usage_Pct'] > conf['D_Limit']]))
            st.divider()

            chart_h, font_s = 450, 16 # Kích thước hình vừa phải

            # Hàng 1: Trạng thái & RAM
            c1, c2 = st.columns(2)
            with c1:
                fig_p = px.pie(df, names='Status', hole=0.4, title="🌐 TỶ LỆ KẾT NỐI",
                               color='Status', color_discrete_map={"🟢 Online": "#2ecc71", "🔴 Offline": "#e74c3c"})
                fig_p.update_traces(textinfo='percent+label', marker=dict(line=dict(color='#000', width=2)))
                fig_p.update_layout(height=chart_h, font=dict(size=font_s))
                st.plotly_chart(fig_p, use_container_width=True)
            with c2:
                fig_r = go.Figure(data=[go.Bar(x=df['ComputerName'], y=df['RAM_Usage_Pct'],
                                               text=df['RAM_Usage_Pct'].astype(str) + '%', textposition='outside',
                                               marker=dict(color=df['RAM_Usage_Pct'], colorscale='Blues', line=dict(color='#000', width=1)))])
                fig_r.update_layout(title="⚡ SỬ DỤNG RAM (%)", yaxis_range=[0, 115], height=chart_h, font=dict(size=font_s))
                st.plotly_chart(fig_r, use_container_width=True)

            # Hàng 2: CPU & Disk
            c3, c4 = st.columns(2)
            with c3:
                fig_cpu = go.Figure(data=[go.Bar(x=df['ComputerName'], y=df['CPU_Temp'],
                                               text=df['CPU_Temp'].astype(str) + '°C', textposition='outside',
                                               marker=dict(color=df['CPU_Temp'], colorscale='Reds', line=dict(color='darkred', width=1)))])
                fig_cpu.update_layout(title="🌡️ NHIỆT ĐỘ CPU (°C)", yaxis_range=[0, 115], height=chart_h, font=dict(size=font_s))
                st.plotly_chart(fig_cpu, use_container_width=True)
            with c4:
                fig_disk = go.Figure(data=[go.Bar(x=df['ComputerName'], y=df['Disk_Usage_Pct'],
                                                text=df['Disk_Usage_Pct'].astype(str) + '%', textposition='outside',
                                                marker=dict(color=df['Disk_Usage_Pct'], colorscale='Oranges', line=dict(color='darkorange', width=1)))])
                fig_disk.update_layout(title="💾 SỬ DỤNG Ổ CỨNG (%)", yaxis_range=[0, 115], height=chart_h, font=dict(size=font_s))
                st.plotly_chart(fig_disk, use_container_width=True)

            st.subheader("📋 CHI TIẾT THIẾT BỊ (TẤT CẢ CỘT)")
            st.dataframe(df.sort_values('Status', ascending=False), use_container_width=True, hide_index=True,
                         column_config={"Status": st.column_config.TextColumn(pinned=True),
                                        "ComputerName": st.column_config.TextColumn(pinned=True),
                                        "IPAddress": st.column_config.TextColumn(pinned=True)})

    elif menu == "📦 Phần mềm":
        st.header("📦 DANH SÁCH PHẦN MỀM")
        st.dataframe(pd.read_sql("SELECT * FROM InstalledSoftware", engine), use_container_width=True, hide_index=True)

    elif menu == "📜 Nhật ký":
        st.header("📜 NHẬT KÝ THAY ĐỔI")
        st.dataframe(pd.read_sql("SELECT * FROM SoftwareChanges ORDER BY ChangeTime DESC", engine), use_container_width=True, hide_index=True)

    elif menu == "⚙️ Cài đặt":
        st.header("⚙️ THIẾT LẬP")
        with st.form("config_form"):
            ca, cb = st.columns(2)
            with ca:
                new_tl = st.slider("Ngưỡng CPU (°C)", 40, 95, int(conf['T_Limit']))
                new_rl = st.slider("Ngưỡng RAM (%)", 50, 100, int(conf['R_Limit']))
                new_dl = st.slider("Ngưỡng Disk (%)", 50, 100, int(conf['D_Limit']))
            with cb:
                new_t = st.text_input("Bot Token", value=conf['T_Token'], type="password")
                new_tid = st.text_input("Chat ID", value=conf['T_ID'])
                new_gu = st.text_input("Gmail Admin", value=conf['G_User'])
                new_gp = st.text_input("App Pass", value=conf['G_Pass'], type="password")
                new_gr = st.text_input("Email nhận", value=conf['G_Recv'])
            if st.form_submit_button("💾 LƯU THAY ĐỔI"):
                with engine.connect() as conn:
                    conn.execute(text("UPDATE AppConfig SET T_Token=:t, T_ID=:tid, G_User=:gu, G_Pass=:gp, G_Recv=:gr, T_Limit=:tl, R_Limit=:rl, D_Limit=:dl WHERE ID = 1"),
                                 {"t": new_t, "tid": new_tid, "gu": new_gu, "gp": new_gp, "gr": new_gr, "tl": new_tl, "rl": new_rl, "dl": new_dl})
                    conn.commit()
                st.success("✅ ĐÃ LƯU!"); time.sleep(1); st.rerun()

except Exception as e:
    st.error(f"❌ Lỗi: {e}")

time.sleep(120); st.rerun()
