import streamlit as st


st.set_page_config(page_title="Ask HR · AtliQ", page_icon=":material/menu_book:")

QUESTIONS = [
    ("beach_access", "How many casual leave days do I get?"),
    ("calendar_month", "How long is the probation period?"),
    ("medical_services", "How many sick days can I take?"),
    ("work_outline", "What is the notice period for Band 4?"),
]


def new_chat():
    st.session_state.messages = []
    st.session_state.pop("pending", None)


def ask(question):
    st.session_state.messages.append({"role": "user", "text": question})
    st.session_state.pending = question


def render(message):
    role = message["role"]
    avatar = ":material/menu_book:" if role == "assistant" else ":material/person:"
    with st.chat_message(role, avatar=avatar):
        if role == "user":
            st.text(message["text"])
        else:
            st.markdown(message["text"])
            # with st.expander("Policy excerpts"):
            #     for index, excerpt in enumerate(message["sources"], 1):
            #         st.text(f"[{index}] {excerpt}")


messages = st.session_state.setdefault("messages", [])
st.html("""
<style>
.stMainBlockContainer {padding-top: 4rem;}
.hr-brand {font-size: 1.1rem; font-weight: 700; padding: .4rem 0;}
.hr-brand span {color: #0d9488; margin-right: .55rem;}
.hr-welcome {background: linear-gradient(115deg,#073b40,#086b63);
    padding: clamp(1.5rem,5vw,2.6rem); border-radius: 22px; color: white;
    position: relative; overflow: hidden; margin: .5rem 0;}
.hr-welcome::after {content: ""; position: absolute; width: 190px; height: 190px;
    border: 1px solid #ffffff30; border-radius: 50%; right: -95px; top: -80px;
    box-shadow: 0 0 0 26px #ffffff0b,0 0 0 55px #ffffff0b,0 0 0 85px #ffffff0b;}
.hr-welcome small {color: #99f6de; letter-spacing: .14em; font-weight: 700;}
.hr-welcome h1 {color: white; font-size: clamp(1.8rem,5vw,2.45rem); padding: .65rem 0;}
.hr-welcome p {color: #dcf5ef; max-width: 29rem; margin: 0;}
.st-key-suggestions button {justify-content: flex-start; text-align: left;
    min-height: 4.4rem; border-radius: 14px; padding: .8rem;}
.st-key-suggestions button:hover {border-color: #0d9488; color: #0d9488;}
.st-key-suggestions [data-testid="stIconMaterial"] {color: #0d9488;}
</style>
""")
with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
    st.html('<div class="hr-brand"><span>AtliQ</span> Ask HR</div>', width="content")
    st.button("New chat", icon=":material/add:", on_click=new_chat, disabled=not messages)

if not messages:
    st.html("""
    <section class="hr-welcome">
        <small>EMPLOYEE HANDBOOK</small>
        <h1>What would you like to know?</h1>
        <p>Ask about AtliQ HR policies and check the relevant sections alongside each answer.</p>
    </section>
    """)
    st.markdown("**Try a question**")
    with st.container(key="suggestions"):
        columns = st.columns(2)
        for i, (icon, question) in enumerate(QUESTIONS):
            columns[i % 2].button(question, icon=f":material/{icon}:", width="stretch",
                                  on_click=ask, args=(question,))
    st.caption("Questions and relevant policy excerpts are sent to OpenAI. Leave out personal details.")

for message in messages:
    render(message)

if question := st.session_state.pop("pending", None):
    try:
        with st.spinner("Checking the handbook…"):
            from rag import answer_with_sources, DatabaseBusyError

            try:
                answer, sources = answer_with_sources(question)
            except DatabaseBusyError as error:
                st.error(str(error))
                answer = None
    except Exception as error:
        st.error(f"Couldn’t retrieve an answer ({type(error).__name__}). Check your connection, API key and local database.")
    else:
        if answer is not None:
            messages.append({"role": "assistant", "text": answer, "sources": sources})
            render(messages[-1])

if messages and messages[-1]["role"] == "user":
    st.button("Try again", icon=":material/refresh:",
              on_click=lambda: st.session_state.update(pending=messages[-1]["text"]))

if prompt := st.chat_input("Ask about an HR policy…"):
    if prompt.strip():
        ask(prompt.strip())
        st.rerun()
