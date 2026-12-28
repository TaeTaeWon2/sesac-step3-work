"""매니저가 아이돌 일정을 등록하고 확인하는 화면입니다."""

from datetime import datetime, timedelta, timezone

import streamlit as st

import api_client

if st.session_state["member"]["role"] != "manager":
    st.error("매니저만 이 페이지를 사용할 수 있어요.")
    st.stop()

st.title("매니저 페이지")
token = st.session_state["token"]
idols = {idol["idol_number"]: idol["name"] for idol in api_client.request("GET", "/idols")}
if not idols:
    st.info("일정을 등록할 아이돌이 없어요.")
    st.stop()

idol_numbers = list(idols)
idol_number = st.selectbox(
    "아이돌", idol_numbers, index=idol_numbers.index(4) if 4 in idols else 0,
    format_func=idols.__getitem__, key="manager_idol",
)
st.subheader("일정 등록")
kst = timezone(timedelta(hours=9))
default_start = datetime.now(kst).replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
with st.form("create_schedule"):
    title = st.text_input("일정 제목")
    kind = st.text_input("일정 종류", value="라이브 방송")
    date_col, time_col = st.columns(2)
    starts_date = date_col.date_input("시작 날짜 (한국 시간)", value=default_start.date())
    starts_time = time_col.time_input(
        "시작 시각 (한국 시간)", value=default_start.time(), step=timedelta(minutes=1),
    )
    if st.form_submit_button("일정 등록", type="primary"):
        if not title.strip() or not kind.strip():
            st.error("일정 제목과 종류를 입력해 주세요.")
        else:
            starts_at = datetime.combine(starts_date, starts_time).isoformat(timespec="minutes")
            try:
                api_client.request(
                    "POST", "/manager/schedules", token=token,
                    data={
                        "idol_number": idol_number, "title": title.strip(),
                        "kind": kind.strip(), "starts_at": starts_at,
                    },
                )
            except api_client.ApiError as error:
                if error.status == 401:
                    raise
                st.error(str(error))
            else:
                st.success("일정을 등록했어요.")

st.subheader("일정 목록")
schedules = api_client.request("GET", "/schedules", params={"idol_number": idol_number})
if schedules:
    st.dataframe(
        [
            {"일정": row["title"], "종류": row["kind"], "시작 시각": row["starts_at"].replace("T", " ")}
            for row in schedules
        ],
        hide_index=True,
        width="stretch",
    )
else:
    st.caption("등록된 일정이 없어요.")
