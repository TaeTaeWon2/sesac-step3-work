"""로그인과 역할에 따라 페이지를 구성하는 Streamlit 진입점."""

import streamlit as st

import api_client

st.set_page_config(page_title="나루엔 온실", page_icon="🌱", layout="wide")
st.html("""
<style>
@media (prefers-color-scheme: light) {
    .stApp {background: #f8f7f1; color: #25372d;}
    [data-testid="stSidebar"] {background: #eef1e8;}
    [data-testid="stHeader"] {background: #f8f7f1;}
    [data-testid="stHeading"] h1, [data-testid="stHeading"] h2,
    [data-testid="stHeading"] h3 {color: #294537;}
    [data-testid="stChatMessage"] {border: 1px solid #dce6d9;}
}
[data-testid="stChatMessage"] {border-radius: 14px; margin: 5px 0;}
[data-testid="stText"] pre {white-space: pre-wrap; overflow-wrap: anywhere;}
</style>
""")

member = None
if token := st.session_state.get("token"):
    try:
        member = api_client.request("GET", "/auth/me", token=token)
    except api_client.ApiError as error:
        if error.status != 401:
            st.error(str(error))
            st.button("다시 연결")
            st.stop()
        st.session_state.clear()
        st.session_state["login_notice"] = "로그인이 만료됐어요. 다시 로그인해 주세요."

st.session_state["member"] = member
with st.sidebar:
    st.title("나루엔 온실")
    if member is not None:
        st.text(member["nickname"])
        st.caption("매니저" if member["role"] == "manager" else "팬")
        st.button("로그아웃", on_click=st.session_state.clear)

if member is None:
    pages = [st.Page("account.py", title="로그인 · 회원 가입", icon=":material/person:")]
else:
    pages = [st.Page("fan.py", title="팬 페이지", icon=":material/chat:")]
    if member["role"] == "manager":
        pages.append(st.Page("manager.py", title="매니저 페이지", icon=":material/event:"))

page = st.navigation(pages)
try:
    page.run()
except api_client.ApiError as error:
    if error.status == 401 and st.session_state.get("token"):
        st.session_state.clear()
        st.session_state["login_notice"] = "로그인이 만료됐어요. 다시 로그인해 주세요."
        st.rerun()
    st.error(str(error))
