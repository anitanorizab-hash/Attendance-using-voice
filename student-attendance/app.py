import streamlit as st
import pandas as pd
import time
import os
from dotenv import load_dotenv
from datetime import datetime

from utils.attendance import (
    load_students,
    init_attendance,
    mark_present,
    mark_absent,
    get_summary,
    export_to_csv,
    export_to_excel,
)
from utils.voice_recognition import listen_once, extract_roll_and_name

load_dotenv()

# ── Page Config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Voice Attendance System",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .present-row  { background-color: #d4edda !important; color: #155724; font-weight: 600; }
    .absent-row   { background-color: #f8d7da !important; color: #721c24; }
    .status-badge-present {
        background: #28a745; color: white; padding: 3px 10px;
        border-radius: 12px; font-size: 13px; font-weight: 600;
    }
    .status-badge-absent {
        background: #dc3545; color: white; padding: 3px 10px;
        border-radius: 12px; font-size: 13px;
    }
    .mic-active { animation: pulse 1s infinite; }
    @keyframes pulse {
        0%   { box-shadow: 0 0 0 0 rgba(220,53,69,.7); }
        70%  { box-shadow: 0 0 0 10px rgba(220,53,69,0); }
        100% { box-shadow: 0 0 0 0 rgba(220,53,69,0); }
    }
    .stButton > button { width: 100%; }
    .metric-card {
        background: #f8f9fa; border-radius: 10px;
        padding: 15px; text-align: center;
        border: 1px solid #dee2e6;
    }
</style>
""", unsafe_allow_html=True)


# ── Session State Init ───────────────────────────────────────────────────────
def init_state():
    if "students_df" not in st.session_state:
        st.session_state.students_df = None
    if "attendance_df" not in st.session_state:
        st.session_state.attendance_df = None
    if "log" not in st.session_state:
        st.session_state.log = []
    if "session_started" not in st.session_state:
        st.session_state.session_started = False
    if "last_transcript" not in st.session_state:
        st.session_state.last_transcript = ""
    if "listening" not in st.session_state:
        st.session_state.listening = False


init_state()


# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🎙️ Voice Attendance")
    st.markdown("---")

    st.subheader("📋 Class Setup")
    class_name = st.text_input("Class", value="10", key="class_input")
    section = st.text_input("Section", value="A", key="section_input")
    date_str = st.date_input("Date", value=datetime.today()).strftime("%Y-%m-%d")

    st.markdown("---")
    st.subheader("📁 Student List")
    upload_option = st.radio("Source", ["Use sample list", "Upload CSV"])

    if upload_option == "Upload CSV":
        uploaded = st.file_uploader(
            "Upload students.csv", type=["csv"],
            help="Columns: roll_number, name, class, section"
        )
        if uploaded:
            df = pd.read_csv(uploaded)
            df["roll_number"] = df["roll_number"].astype(int)
            st.session_state.students_df = df
            st.success(f"Loaded {len(df)} students")
    else:
        if st.button("Load Sample List"):
            st.session_state.students_df = load_students("data/students.csv")
            st.success(f"Loaded {len(st.session_state.students_df)} students")

    st.markdown("---")
    if st.session_state.students_df is not None and not st.session_state.session_started:
        if st.button("▶ Start Attendance Session", type="primary"):
            st.session_state.attendance_df = init_attendance(st.session_state.students_df)
            st.session_state.session_started = True
            st.session_state.log = []
            st.rerun()

    if st.session_state.session_started:
        if st.button("🔄 Reset Session"):
            st.session_state.attendance_df = init_attendance(st.session_state.students_df)
            st.session_state.log = []
            st.rerun()

        st.markdown("---")
        st.subheader("📥 Export")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("CSV"):
                path = export_to_csv(st.session_state.attendance_df, class_name, section)
                st.success(f"Saved: {path}")
        with col2:
            if st.button("Excel"):
                path = export_to_excel(st.session_state.attendance_df, class_name, section)
                st.success(f"Saved: {path}")

        # Download buttons
        if st.session_state.attendance_df is not None:
            csv_data = st.session_state.attendance_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                "⬇ Download CSV", csv_data,
                file_name=f"attendance_{class_name}_{section}_{date_str}.csv",
                mime="text/csv"
            )


# ── Main Area ────────────────────────────────────────────────────────────────
st.title("🎙️ Voice-Based Student Attendance System")
st.caption(f"Class {class_name} — Section {section} — {date_str}")

if not st.session_state.session_started:
    st.info("👈 Load a student list and click **Start Attendance Session** in the sidebar.")
    st.markdown("""
    ### How it works
    1. **Load** your student list (sample or upload CSV)
    2. **Start** the attendance session
    3. **Click** the microphone button and call out the roll number + name
    4. The system **auto-detects** and marks the student **Present**
    5. Remaining students are automatically marked **Absent**
    6. **Export** the sheet when done

    ### Voice Examples
    - *"Roll number 5, Bhavesh Mehta"*
    - *"Seven Gauri Desai"*
    - *"14 Meera"*
    """)
    st.stop()


# ── Summary Cards ────────────────────────────────────────────────────────────
summary = get_summary(st.session_state.attendance_df)

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.metric("Total Students", summary["total"])
with c2:
    st.metric("Present ✅", summary["present"], delta=None)
with c3:
    st.metric("Absent ❌", summary["absent"], delta=None)
with c4:
    st.metric("Attendance %", f"{summary['percentage']}%")

st.markdown("---")

# ── Voice Input Section ──────────────────────────────────────────────────────
st.subheader("🎙️ Mark Attendance by Voice")

col_voice, col_manual = st.columns([1, 1])

with col_voice:
    st.markdown("#### Microphone Input")
    st.info("Click **Listen** then speak: *'Roll number 5, Arjun Patel'*")

    if st.button("🎙️ Listen (Click & Speak)", type="primary", key="mic_btn"):
        with st.spinner("🔴 Listening... Speak now!"):
            transcript, error = listen_once(timeout=6, phrase_time_limit=8)

        if error:
            st.error(f"⚠️ {error}")
        elif transcript:
            st.session_state.last_transcript = transcript
            st.success(f"🗣️ Heard: **\"{transcript}\"**")

            roll, name, confidence = extract_roll_and_name(
                transcript, st.session_state.students_df
            )

            if roll and confidence >= 60:
                st.session_state.attendance_df = mark_present(
                    st.session_state.attendance_df, roll
                )
                msg = f"✅ Roll {roll} — **{name}** marked **Present** (confidence: {confidence}%)"
                st.session_state.log.append({
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "transcript": transcript,
                    "roll": roll,
                    "name": name,
                    "action": "Present",
                    "confidence": confidence,
                })
                st.success(msg)
                st.rerun()
            else:
                st.warning(
                    f"Could not match any student from: **\"{transcript}\"**\n\n"
                    "Try saying: *Roll number followed by the student name*"
                )

with col_manual:
    st.markdown("#### Manual Override")
    st.caption("Correct misrecognised entries here.")

    if st.session_state.students_df is not None:
        options = [
            f"{row['roll_number']} — {row['name']}"
            for _, row in st.session_state.students_df.iterrows()
        ]
        selected = st.selectbox("Select Student", options, key="manual_select")
        m1, m2 = st.columns(2)
        with m1:
            if st.button("✅ Mark Present", key="btn_present"):
                roll = int(selected.split("—")[0].strip())
                name = selected.split("—")[1].strip()
                st.session_state.attendance_df = mark_present(
                    st.session_state.attendance_df, roll
                )
                st.session_state.log.append({
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "transcript": "Manual",
                    "roll": roll,
                    "name": name,
                    "action": "Present",
                    "confidence": 100,
                })
                st.rerun()
        with m2:
            if st.button("❌ Mark Absent", key="btn_absent"):
                roll = int(selected.split("—")[0].strip())
                name = selected.split("—")[1].strip()
                st.session_state.attendance_df = mark_absent(
                    st.session_state.attendance_df, roll
                )
                st.session_state.log.append({
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "transcript": "Manual",
                    "roll": roll,
                    "name": name,
                    "action": "Absent",
                    "confidence": 100,
                })
                st.rerun()

st.markdown("---")

# ── Attendance Table ─────────────────────────────────────────────────────────
st.subheader("📋 Attendance Sheet")

tab1, tab2, tab3 = st.tabs(["All Students", "Present Only", "Absent Only"])

def style_row(row):
    if row["Status"] == "Present":
        return ["background-color: #d4edda; color: #155724"] * len(row)
    return ["background-color: #f8d7da; color: #721c24"] * len(row)

display_df = st.session_state.attendance_df[["roll_number", "name", "status", "marked_at"]].copy()
display_df.columns = ["Roll No.", "Name", "Status", "Marked At"]

with tab1:
    st.dataframe(
        display_df.style.apply(style_row, axis=1),
        use_container_width=True, height=450
    )

with tab2:
    present_df = display_df[display_df["Status"] == "Present"]
    if present_df.empty:
        st.info("No students marked present yet.")
    else:
        st.dataframe(
            present_df.style.apply(style_row, axis=1),
            use_container_width=True
        )

with tab3:
    absent_df = display_df[display_df["Status"] == "Absent"]
    if absent_df.empty:
        st.success("All students are present!")
    else:
        st.dataframe(
            absent_df.style.apply(style_row, axis=1),
            use_container_width=True
        )

# ── Activity Log ─────────────────────────────────────────────────────────────
if st.session_state.log:
    st.markdown("---")
    st.subheader("📝 Activity Log")
    log_df = pd.DataFrame(st.session_state.log[::-1])  # newest first
    st.dataframe(log_df, use_container_width=True, height=200)
