import streamlit as st
from supabase import create_client

from auth import register_user, login_user, logout_user

from database import (
    get_entries,
    add_entry,
    update_entry,
    delete_entry
)

from gemini_ai import ask_gemini

from datetime import date, datetime

# -----------------------------------
# PAGE CONFIGURATION
# -----------------------------------

st.set_page_config(
    page_title="Daily Journal",
    page_icon="📔",
    layout="wide"
)


# -----------------------------------
# CUSTOM DESIGN
# -----------------------------------

if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = True

if st.session_state.dark_mode:
    st.markdown("""
    <style>
    .stApp {
        background-color: #101827;
        color: #f8fafc;
    }
    [data-testid="stSidebar"] {
        background-color: #172235;
    }
    [data-testid="stMetric"] {
        background-color: #1e293b;
        padding: 15px;
        border-radius: 12px;
    }
    </style>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
    <style>
    .stApp {
        background-color: #f5f7fb;
        color: #172033;
    }
    [data-testid="stSidebar"] {
        background-color: #e9eef7;
    }
    [data-testid="stMetric"] {
        background-color: white;
        padding: 15px;
        border-radius: 12px;
    }
    </style>
    """, unsafe_allow_html=True)


# -----------------------------------
# SESSION STATE
# -----------------------------------

if "client" not in st.session_state:
    st.session_state.client = None

if "user" not in st.session_state:
    st.session_state.user = None


# -----------------------------------
# SUPABASE CONNECTION
# -----------------------------------

def create_supabase_client(url, key):
    return create_client(url, key)


try:
    supabase_url = st.secrets["SUPABASE_URL"]
    supabase_key = st.secrets["SUPABASE_ANON_KEY"]

    if st.session_state.client is None:
        st.session_state.client = create_supabase_client(
            supabase_url,
            supabase_key
        )

except Exception:
    st.error("Supabase connection is not configured.")
    st.info(
        "Please add SUPABASE_URL and SUPABASE_ANON_KEY "
        "in Streamlit App Secrets."
    )
    st.stop()


client = st.session_state.client


# -----------------------------------
# HEADER
# -----------------------------------

st.title("📔 Daily Journal")
st.caption("Your personal space to write, reflect and grow.")

st.divider()


# -----------------------------------
# LOGIN AND REGISTRATION
# -----------------------------------

if st.session_state.user is None:

    login_tab, signup_tab = st.tabs([
        "🔐 Login",
        "📝 Create Account"
    ])

    with login_tab:

        st.subheader("Welcome Back")

        with st.form("login_form"):

            email = st.text_input("Email Address")

            password = st.text_input(
                "Password",
                type="password"
            )

            login_button = st.form_submit_button(
                "Login",
                use_container_width=True
            )

        if login_button:

            if not email or not password:
                st.warning("Please enter your email and password.")

            else:
                try:
                    response = login_user(
                        client,
                        email.strip(),
                        password
                    )

                    if response.user:

                        st.session_state.user = {
                            "id": response.user.id,
                            "email": response.user.email
                        }

                        st.success("Login successful!")
                        st.rerun()

                    else:
                        st.error("Login failed.")

                except Exception:
                    st.error(
                        "Login failed. Check your email and password."
                    )

    with signup_tab:

        st.subheader("Create Your Personal Account")

        with st.form("signup_form"):

            new_email = st.text_input("Email Address")

            new_password = st.text_input(
                "Create Password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            signup_button = st.form_submit_button(
                "Create Account",
                use_container_width=True
            )

        if signup_button:

            if not new_email or not new_password:
                st.warning("Please fill in all fields.")

            elif new_password != confirm_password:
                st.error("Passwords do not match.")

            elif len(new_password) < 8:
                st.error("Password must be at least 8 characters.")

            else:

                try:
                    response = register_user(
                        client,
                        new_email.strip(),
                        new_password
                    )

                    if response.session and response.user:

                        st.session_state.user = {
                            "id": response.user.id,
                            "email": response.user.email
                        }

                        st.success("Account created successfully!")
                        st.rerun()

                    else:
                        st.success(
                            "Account created! Please verify your "
                            "email if email confirmation is enabled, "
                            "then login."
                        )

                except Exception:
                    st.error(
                        "Registration failed. "
                        "Check your email or try another email."
                    )

    st.stop()


# -----------------------------------
# LOGGED-IN USER
# -----------------------------------

user = st.session_state.user
user_id = user["id"]


# -----------------------------------
# SIDEBAR
# -----------------------------------

with st.sidebar:

    st.title("📔 My Journal")

    st.write("Logged in as:")
    st.caption(user["email"])

    st.divider()

    st.subheader("Appearance")

    st.session_state.dark_mode = st.toggle(
        "Dark Mode",
        value=st.session_state.dark_mode
    )

    if st.button("Apply Theme", use_container_width=True):
        st.rerun()

    st.divider()

    if st.button(
        "🚪 Logout",
        use_container_width=True
    ):

        try:
            logout_user(client)
        except Exception:
            pass

        st.session_state.user = None
        st.rerun()


# -----------------------------------
# LOAD JOURNAL ENTRIES
# -----------------------------------

try:
    entries = get_entries(client, user_id)

except Exception:
    st.error("Could not load your journal entries.")
    st.stop()


# -----------------------------------
# DASHBOARD
# -----------------------------------

st.header("Hello! 👋")
st.write("Welcome to your personal journal dashboard.")

today = date.today()

today_entries = [
    entry for entry in entries
    if entry["entry_date"] == str(today)
]

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Total Entries", len(entries))

with col2:
    st.metric("Today's Entries", len(today_entries))

with col3:
    st.metric(
        "Journal Days",
        len(set(entry["entry_date"] for entry in entries))
    )

st.divider()


# -----------------------------------
# NAVIGATION
# -----------------------------------

write_tab, history_tab, search_tab, ai_tab = st.tabs([
    "✍️ Write Journal",
    "📚 Journal History",
    "🔎 Search Journal",
    "🤖 Gemini AI"
])


# -----------------------------------
# WRITE JOURNAL
# -----------------------------------

with write_tab:

    st.subheader("Write About Your Day")

    with st.form("new_journal_form", clear_on_submit=True):

        entry_title = st.text_input(
            "Journal Title",
            placeholder="Example: My Wonderful Day"
        )

        entry_date = st.date_input(
            "Date",
            value=today
        )

        mood = st.selectbox(
            "How are you feeling today?",
            [
                "😊 Happy",
                "😢 Sad",
                "😌 Calm",
                "😡 Angry",
                "🤩 Excited",
                "😴 Tired",
                "😐 Normal",
                "❤️ Grateful"
            ]
        )

        content = st.text_area(
            "Your Journal",
            placeholder="Write everything you want to remember...",
            height=220
        )

        save_button = st.form_submit_button(
            "💾 Save Journal",
            use_container_width=True
        )

    if save_button:

        if not entry_title.strip() or not content.strip():
            st.warning("Please enter both title and journal content.")

        else:

            try:
                add_entry(
                    client,
                    user_id,
                    entry_title.strip(),
                    content.strip(),
                    mood,
                    entry_date
                )

                st.success("Your journal has been saved!")
                st.rerun()

            except Exception:
                st.error("Could not save your journal. Please try again.")


# -----------------------------------
# JOURNAL HISTORY
# -----------------------------------

with history_tab:

    st.subheader("📚 Your Previous Journals")

    if not entries:

        st.info("You have not written any journal entries yet.")

    else:

        for entry in entries:

            entry_id = entry["id"]

            with st.expander(
                f'{entry["entry_date"]} | {entry["title"]} | {entry["mood"]}'
            ):

                st.write("**Journal Date:**", entry["entry_date"])
                st.write("**Mood:**", entry["mood"])

                st.write(entry["content"])

                st.divider()

                st.write("### Edit Journal")

                with st.form(f"edit_form_{entry_id}"):

                    edit_title = st.text_input(
                        "Title",
                        value=entry["title"],
                        key=f"title_{entry_id}"
                    )

                    edit_content = st.text_area(
                        "Content",
                        value=entry["content"],
                        height=150,
                        key=f"content_{entry_id}"
                    )

                    mood_options = [
                        "😊 Happy",
                        "😢 Sad",
                        "😌 Calm",
                        "😡 Angry",
                        "🤩 Excited",
                        "😴 Tired",
                        "😐 Normal",
                        "❤️ Grateful"
                    ]

                    current_mood = entry["mood"]

                    mood_index = (
                        mood_options.index(current_mood)
                        if current_mood in mood_options
                        else 0
                    )

                    edit_mood = st.selectbox(
                        "Mood",
                        mood_options,
                        index=mood_index,
                        key=f"mood_{entry_id}"
                    )

                    edit_date = st.date_input(
                        "Date",
                        value=date.fromisoformat(entry["entry_date"]),
                        key=f"date_{entry_id}"
                    )

                    update_button = st.form_submit_button(
                        "Update Journal"
                    )

                if update_button:

                    if not edit_title.strip() or not edit_content.strip():
                        st.warning("Title and content cannot be empty.")

                    else:

                        try:
                            update_entry(
                                client,
                                user_id,
                                entry_id,
                                edit_title.strip(),
                                edit_content.strip(),
                                edit_mood,
                                edit_date
                            )

                            st.success("Journal updated successfully!")
                            st.rerun()

                        except Exception:
                            st.error("Could not update journal.")

                if st.button(
                    "🗑️ Delete Journal",
                    key=f"delete_{entry_id}"
                ):

                    try:
                        delete_entry(
                            client,
                            user_id,
                            entry_id
                        )

                        st.success("Journal deleted.")
                        st.rerun()

                    except Exception:
                        st.error("Could not delete journal.")


# -----------------------------------
# SEARCH JOURNAL
# -----------------------------------

with search_tab:

    st.subheader("🔎 Find Your Old Journals")

    search_text = st.text_input(
        "Search by title or journal content",
        placeholder="Type something to search..."
    )

    if search_text:

        query = search_text.lower()

        filtered_entries = [
            entry for entry in entries
            if query in entry["title"].lower()
            or query in entry["content"].lower()
            or query in entry["mood"].lower()
            or query in entry["entry_date"].lower()
        ]

    else:
        filtered_entries = entries

    st.write(
        f"Found {len(filtered_entries)} journal entries."
    )

    if not filtered_entries:

        st.info("No matching journal found.")

    else:

        for entry in filtered_entries:

            with st.expander(
                f'{entry["entry_date"]} | {entry["title"]}'
            ):

                st.write("**Mood:**", entry["mood"])
                st.write(entry["content"])
# -----------------------------------
# GEMINI AI ASSISTANT
# -----------------------------------

with ai_tab:

    st.subheader("🤖 Gemini AI Journal Assistant")

    st.write(
        "Use Google Gemini AI to improve, summarize "
        "and understand your journal."
    )

    st.info(
        "Your journal text will be sent to Google's Gemini API "
        "only when you click the Generate button."
    )

    try:
        gemini_api_key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        gemini_api_key = None

    ai_task = st.selectbox(
        "Choose an AI Feature",
        [
            "Improve Journal",
            "Summarize Journal",
            "Mood Analysis",
            "Daily Suggestions",
            "Journal Title"
        ]
    )

    ai_source = st.radio(
        "Choose Journal Source",
        [
            "Write new text",
            "Use saved journal"
        ]
    )

    ai_text = ""

    if ai_source == "Write new text":

        ai_text = st.text_area(
            "Enter your journal text",
            height=200,
            placeholder="Write something about your day..."
        )

    else:

        if entries:

            journal_options = {
                f'{e["entry_date"]} - {e["title"]}': e
                for e in entries
            }

            selected_journal = st.selectbox(
                "Select a saved journal",
                list(journal_options.keys())
            )

            ai_text = journal_options[selected_journal]["content"]

            with st.expander("View selected journal"):
                st.write(ai_text)

        else:
            st.warning("You have no saved journals yet.")

    if st.button(
        "✨ Generate with Gemini AI",
        use_container_width=True
    ):

        if not gemini_api_key:
            st.error(
                "Gemini API key is missing. "
                "Add GEMINI_API_KEY in Streamlit Secrets."
            )

        elif not ai_text.strip():
            st.warning("Please enter or select a journal first.")

        else:

            try:

                with st.spinner("Gemini AI is thinking..."):

                    ai_result = ask_gemini(
                        gemini_api_key,
                        ai_task,
                        ai_text
                    )

                st.session_state["gemini_result"] = ai_result

                st.success("AI response generated!")

            except Exception as error:

                st.error(
                    "Gemini AI could not generate a response. "
                    "Check your API key, model access and quota."
                )

                st.caption(str(error))

    if "gemini_result" in st.session_state:

        st.divider()

        st.subheader("✨ Gemini AI Result")

        st.markdown(st.session_state["gemini_result"])

        st.download_button(
            "⬇️ Download AI Result",
            data=st.session_state["gemini_result"],
            file_name="journal_ai_result.txt",
            mime="text/plain",
            use_container_width=True
        )

        if st.button("Clear AI Result"):
            del st.session_state["gemini_result"]
            st.rerun()

# -----------------------------------
# FOOTER
# -----------------------------------

st.divider()

st.caption(
    "📔 Daily Journal | Your memories, your private space."
)
