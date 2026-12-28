"""팬 가입과 아이디·비밀번호 로그인 화면입니다."""

import streamlit as st

import api_client

st.title("나루엔 온실")
if notice := st.session_state.pop("login_notice", None):
    st.info(notice)

login_tab, signup_tab = st.tabs(["로그인", "회원 가입"])

with login_tab, st.form("login", clear_on_submit=True):
    username = st.text_input("아이디")
    password = st.text_input("비밀번호", type="password")
    if st.form_submit_button("로그인", type="primary"):
        try:
            result = api_client.request(
                "POST", "/auth/login", data={"username": username, "password": password},
            )
        except api_client.ApiError as error:
            st.error(str(error))
        else:
            st.session_state["token"] = result["access_token"]
            st.rerun()

with signup_tab, st.form("signup", clear_on_submit=True):
    new_username = st.text_input("아이디")
    new_password = st.text_input("비밀번호", type="password")
    nickname = st.text_input("닉네임")
    if st.form_submit_button("가입하기", type="primary"):
        try:
            api_client.request(
                "POST", "/auth/signup",
                data={"username": new_username, "password": new_password, "nickname": nickname},
            )
        except api_client.ApiError as error:
            st.error(str(error))
        else:
            st.success("팬 계정을 만들었어요. 로그인 탭에서 로그인해 주세요.")
