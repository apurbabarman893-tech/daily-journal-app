import streamlit as st
from supabase import create_client

from datetime import date, datetime

from auth import register_user, login_user, logout_user

from database import (
    get_entries,
    add_entry,
    update_entry,
    delete_entry
)

from gemini_ai import ask_gemini


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Daily Journal AI",
    page_icon="📔",
    layout="wide"
)


# ==========================================
# SESSION STATE
# ==========================================

if "user" not in st.session_state:
    st.session_state.user = None

if "supabase" not in st.session_state:
    st.session_state.supabase = None

if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = True


# ==========================================
# THEME SETTINGS
# ==========================================

if st.session_state.dark_mode:
    background = "#101827"
    card_background = "#1e293b"
    text_color = "#f1f5f9"
    input_background = "#334155"
else:
    background = "#f8fafc"
    card_background = "#ffffff"
    text_color = "#1e293b"
    input_background = "#f1f5f9"


st.markdown(
    f"""
    <style>
    .stApp {{
        background-color: {background};
        color: {text_color};
    }}

    [data-testid="stSidebar"] {{
        background-color: {card_background};
    }}

    h1, h2, h3, p, label {{
        color: {text_color};
    }}

    div[data-testid="stMetric"] {{
        background-color: {card_background};
        padding: 18px;
        border-radius: 12px;
    }}

    div[data-testid="stForm"] {{
        background-color: {card_background};
        padding: 18px;
        border-radius: 12px;
    }}

    .stTextInput input,
    .stTextArea textarea,
    .stSelectbox div[data-baseweb="select"] {{
        background-color: {input_background};
    }}

    </style>
    """,
    unsafe_allow_html=True
)


# ==========================================
# SUPABASE CONNECTION
# ==========================================

def create_supabase_client():

    supabase_url = st.secrets.get("SUPABASE_URL", "")
    supabase_key = st.secrets.get("SUPABASE_ANON_KEY", "")

    if not supabase_url or not supabase_key:
        raise ValueError(
            "Supabase URL অথবা Supabase Anon/Publishable Key পাওয়া যায়নি।"
        )

    return create_client(supabase_url, supabase_key)


try:
    if st.session_state.supabase is None:
        st.session_state.supabase = create_supabase_client()

except Exception as error:
    st.error("Supabase Connection Error")
    st.code(str(error))
    st.info(
        "Streamlit Cloud-এর Settings > Secrets-এ "
        "SUPABASE_URL এবং SUPABASE_ANON_KEY পরীক্ষা করো।"
    )
    st.stop()


client = st.session_state.supabase


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def get_user_value(user, key):

    if user is None:
        return None

    if isinstance(user, dict):
        return user.get(key)

    return getattr(user, key, None)


def show_error(error):

    st.error("কোনো সমস্যা হয়েছে।")
    st.code(str(error))


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.title("📔 Daily Journal AI")

    st.write("তোমার প্রতিদিনের অনুভূতি ও অভিজ্ঞতা লিখে রাখো।")

    st.divider()

    if st.button("🌙 / ☀️ Theme Change", use_container_width=True):

        st.session_state.dark_mode = not st.session_state.dark_mode
        st.rerun()

    st.divider()

    if st.session_state.user is not None:

        st.success(
            "Logged in: " +
            str(st.session_state.user.get("email", "User"))
        )

        if st.button("🚪 Logout", use_container_width=True):

            try:
                logout_user(client)
            except Exception:
                pass

            st.session_state.user = None
            st.rerun()


# ==========================================
# LOGIN AND REGISTRATION
# ==========================================

if st.session_state.user is None:

    st.title("📔 Daily Journal AI")
    st.subheader("Welcome! তোমার ব্যক্তিগত Journal-এ প্রবেশ করো।")

    login_tab, register_tab = st.tabs(
        ["🔐 Login", "📝 Create Account"]
    )

    # --------------------------------------
    # LOGIN
    # --------------------------------------

    with login_tab:

        st.subheader("Login to Your Account")

        with st.form("login_form"):

            login_email = st.text_input(
                "Email Address",
                placeholder="Enter your email"
            )

            login_password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password"
            )

            login_submit = st.form_submit_button(
                "Login",
                use_container_width=True
            )

        if login_submit:

            if not login_email or not login_password:

                st.warning("Email এবং Password দুটোই লিখতে হবে।")

            else:

                try:

                    response = login_user(
                        client,
                        login_email,
                        login_password
                    )

                    user = get_user_value(response, "user")

                    if user is None:
                        raise ValueError(
                            "Login সফল হয়নি। Email confirmation এবং "
                            "Supabase Auth settings পরীক্ষা করো।"
                        )

                    user_id = get_user_value(user, "id")

                    if not user_id:
                        raise ValueError("User ID পাওয়া যায়নি।")

                    st.session_state.user = {
                        "id": str(user_id),
                        "email": login_email.strip()
                    }

                    st.success("Login Successful!")
                    st.rerun()

                except Exception as error:

                    show_error(error)

    # --------------------------------------
    # REGISTRATION
    # --------------------------------------

    with register_tab:

        st.subheader("Create a New Account")

        with st.form("register_form"):

            register_email = st.text_input(
                "Email Address",
                placeholder="Enter your email",
                key="register_email"
            )

            register_password = st.text_input(
                "Create Password",
                type="password",
                placeholder="Minimum 6 characters",
                key="register_password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password",
                placeholder="Enter password again"
            )

            register_submit = st.form_submit_button(
                "Create Account",
                use_container_width=True
            )

        if register_submit:

            if not register_email or not register_password:

                st.warning("সব তথ্য পূরণ করো।")

            elif register_password != confirm_password:

                st.error("দুটি Password এক নয়।")

            elif len(register_password) < 6:

                st.error("Password কমপক্ষে 6 অক্ষরের হতে হবে।")

            else:

                try:

                    response = register_user(
                        client,
                        register_email,
                        register_password
                    )

                    session = get_user_value(response, "session")

                    if session is not None:

                        user = get_user_value(response, "user")

                        if user is None:
                            raise ValueError("User information পাওয়া যায়নি।")

                        st.session_state.user = {
                            "id": str(get_user_value(user, "id")),
                            "email": register_email.strip()
                        }

                        st.success("Account তৈরি হয়েছে!")
                        st.rerun()

                    else:

                        st.success(
                            "Account তৈরি হয়েছে। তোমার Email-এ "
                            "Confirmation Link পাঠানো হয়ে থাকলে সেটি Verify করো।"
                        )

                except Exception as error:

                    show_error(error)

    st.stop()


# ==========================================
# LOGGED-IN USER DASHBOARD
# ==========================================

user_id = st.session_state.user["id"]

st.title("📔 My Daily Journal")

st.write(
    "তোমার প্রতিদিনের গল্প, অনুভূতি এবং স্মৃতি এখানে সংরক্ষণ করো।"
)


# ==========================================
# LOAD JOURNAL ENTRIES
# ==========================================

try:

    entries = get_entries(client, user_id)

except Exception as error:

    show_error(error)
    st.stop()


# ==========================================
# DASHBOARD STATISTICS
# ==========================================

total_entries = len(entries)

today_entries = [
    entry for entry in entries
    if str(entry.get("entry_date", "")) == str(date.today())
]

mood_count = {}

for entry in entries:

    mood = entry.get("mood", "Unknown")

    mood_count[mood] = mood_count.get(mood, 0) + 1


col1, col2, col3 = st.columns(3)

with col1:
    st.metric("📚 Total Journals", total_entries)

with col2:
    st.metric("📅 Today's Journals", len(today_entries))

with col3:

    if mood_count:
        most_common_mood = max(
            mood_count,
            key=mood_count.get
        )
    else:
        most_common_mood = "Not Available"

    st.metric("😊 Most Used Mood", most_common_mood)


st.divider()


# ==========================================
# MAIN TABS
# ==========================================

write_tab, history_tab, search_tab, ai_tab = st.tabs(
    [
        "✍️ Write Journal",
        "📚 Journal History",
        "🔎 Search Journal",
        "🤖 Gemini AI"
    ]
)


# ==========================================
# WRITE JOURNAL
# ==========================================

with write_tab:

    st.header("✍️ Write Today's Journal")

    with st.form("new_journal_form", clear_on_submit=True):

        title = st.text_input(
            "Journal Title",
            placeholder="আজকের দিনের শিরোনাম..."
        )

        content = st.text_area(
            "What happened today?",
            placeholder="আজ তোমার দিন কেমন কাটল? এখানে লেখো...",
            height=200
        )

        mood = st.selectbox(
            "How are you feeling?",
            [
                "😊 Happy",
                "😢 Sad",
                "😡 Angry",
                "😌 Calm",
                "😍 Excited",
                "😴 Tired",
                "😰 Stressed",
                "🤔 Confused",
                "💪 Motivated"
            ]
        )

        entry_date = st.date_input(
            "Journal Date",
            value=date.today()
        )

        save_entry = st.form_submit_button(
            "💾 Save Journal",
            use_container_width=True
        )

    if save_entry:

        if not title.strip() or not content.strip():

            st.warning("Journal Title এবং Content লিখতে হবে।")

        else:

            try:

                add_entry(
                    client,
                    user_id,
                    title.strip(),
                    content.strip(),
                    mood,
                    entry_date
                )

                st.success("তোমার Journal সফলভাবে Save হয়েছে!")
                st.rerun()

            except Exception as error:

                show_error(error)


# ==========================================
# JOURNAL HISTORY AND EDIT / DELETE
# ==========================================

with history_tab:

    st.header("📚 Your Journal History")

    if not entries:

        st.info("এখনো কোনো Journal লেখা হয়নি।")

    else:

        for entry in entries:

            with st.expander(
                f"{entry.get('mood', '😊')}  "
                f"{entry.get('title', 'Untitled')}  |  "
                f"{entry.get('entry_date', '')}"
            ):

                st.write(entry.get("content", ""))

                st.caption(
                    "Created: " +
                    str(entry.get("created_at", ""))
                )

                st.divider()

                st.subheader("✏️ Edit Journal")

                with st.form(
                    "edit_form_" + str(entry["id"])
                ):

                    edit_title = st.text_input(
                        "Title",
                        value=entry.get("title", "")
                    )

                    edit_content = st.text_area(
                        "Content",
                        value=entry.get("content", ""),
                        height=150
                    )

                    mood_options = [
                        "😊 Happy",
                        "😢 Sad",
                        "😡 Angry",
                        "😌 Calm",
                        "😍 Excited",
                        "😴 Tired",
                        "😰 Stressed",
                        "🤔 Confused",
                        "💪 Motivated"
                    ]

                    current_mood = entry.get(
                        "mood",
                        "😊 Happy"
                    )

                    if current_mood not in mood_options:
                        mood_options.append(current_mood)

                    edit_mood = st.selectbox(
                        "Mood",
                        mood_options,
                        index=mood_options.index(current_mood)
                    )

                    try:
                        current_date = date.fromisoformat(
                            str(entry.get("entry_date"))
                        )
                    except (ValueError, TypeError):
                        current_date = date.today()

                    edit_date = st.date_input(
                        "Date",
                        value=current_date
                    )

                    update_submit = st.form_submit_button(
                        "Update Journal",
                        use_container_width=True
                    )

                if update_submit:

                    if not edit_title.strip() or not edit_content.strip():

                        st.warning("Title এবং Content খালি রাখা যাবে না।")

                    else:

                        try:

                            update_entry(
                                client,
                                user_id,
                                entry["id"],
                                edit_title.strip(),
                                edit_content.strip(),
                                edit_mood,
                                edit_date
                            )

                            st.success("Journal Update হয়েছে!")
                            st.rerun()

                        except Exception as error:

                            show_error(error)

                if st.button(
                    "🗑️ Delete This Journal",
                    key="delete_" + str(entry["id"]),
                    use_container_width=True
                ):

                    try:

                        delete_entry(
                            client,
                            user_id,
                            entry["id"]
                        )

                        st.success("Journal Delete হয়েছে!")
                        st.rerun()

                    except Exception as error:

                        show_error(error)


# ==========================================
# SEARCH JOURNAL
# ==========================================

with search_tab:

    st.header("🔎 Search Your Journals")

    search_text = st.text_input(
        "Search by title or content",
        placeholder="কোনো শব্দ লিখে Search করো..."
    )

    if search_text.strip():

        search_results = []

        for entry in entries:

            title_text = entry.get("title", "")
            content_text = entry.get("content", "")

            if (
                search_text.lower() in title_text.lower()
                or search_text.lower() in content_text.lower()
            ):

                search_results.append(entry)

        st.write(
            f"Found {len(search_results)} journal(s)."
        )

        if search_results:

            for entry in search_results:

                with st.expander(
                    f"{entry.get('mood', '')} "
                    f"{entry.get('title', 'Untitled')} "
                    f"| {entry.get('entry_date', '')}"
                ):

                    st.write(entry.get("content", ""))

        else:

            st.warning("কোনো Journal পাওয়া যায়নি।")

    else:

        st.info("Journal খুঁজতে উপরের Search Box-এ কিছু লেখো।")


# ==========================================
# GEMINI AI
# ==========================================

with ai_tab:

    st.header("🤖 Gemini AI Journal Assistant")

    st.write(
        "Gemini AI তোমার Journal বুঝতে, সংক্ষেপ করতে "
        "এবং উন্নত করতে সাহায্য করবে।"
    )

    st.divider()

    ai_task = st.selectbox(
        "Choose AI Task",
        [
            "Improve Journal",
            "Summarize Journal",
            "Mood Analysis",
            "Daily Suggestions",
            "Journal Title"
        ]
    )

    journal_source = st.radio(
        "Choose Journal Source",
        [
            "Write New Text",
            "Use Saved Journal"
        ]
    )

    journal_text = ""

    if journal_source == "Write New Text":

        journal_text = st.text_area(
            "Enter your Journal Text",
            height=200,
            placeholder="এখানে তোমার Journal লিখে দাও..."
        )

    else:

        if entries:

            selected_entry = st.selectbox(
                "Select a Saved Journal",
                entries,
                format_func=lambda entry: (
                    str(entry.get("title", "Untitled"))
                    + " | "
                    + str(entry.get("entry_date", ""))
                )
            )

            journal_text = selected_entry.get("content", "")

        else:

            st.info("AI ব্যবহার করার আগে অন্তত একটি Journal Save করো।")

    if st.button(
        "✨ Generate with Gemini AI",
        use_container_width=True
    ):

        if not journal_text.strip():

            st.warning("প্রথমে Journal Text লিখো অথবা একটি Saved Journal নির্বাচন করো।")

        else:

            try:

                gemini_api_key = st.secrets.get(
                    "GEMINI_API_KEY",
                    ""
                )

                if not gemini_api_key:

                    st.error(
                        "Gemini API Key পাওয়া যায়নি। "
                        "Streamlit Cloud Secrets পরীক্ষা করো।"
                    )

                else:

                    with st.spinner(
                        "Gemini AI তোমার Journal বিশ্লেষণ করছে..."
                    ):

                        ai_result = ask_gemini(
                            gemini_api_key,
                            ai_task,
                            journal_text
                        )

                    st.success("AI Result Generated!")

                    st.subheader("🤖 Gemini AI Result")

                    st.markdown(ai_result)

                    st.download_button(
                        label="⬇️ Download AI Result",
                        data=ai_result,
                        file_name="gemini_journal_result.txt",
                        mime="text/plain",
                        use_container_width=True
                    )

            except Exception as error:

                show_error(error)

    st.divider()

    st.caption(
        "Note: AI-এর দেওয়া Mood Analysis বা Suggestions "
        "শুধু সাধারণ সহায়তা; এগুলো কোনো পেশাদার পরামর্শ নয়।"
    )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.markdown(
    """
    <div style="text-align:center;">
        <p>📔 Daily Journal AI</p>
        <p>Your memories. Your feelings. Your personal space.</p>
        <p>Powered by Supabase and Google Gemini AI</p>
    </div>
    """,
    unsafe_allow_html=True
)
