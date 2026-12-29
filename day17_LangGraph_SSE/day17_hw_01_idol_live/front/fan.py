"""아이돌 프로필, 대화, 일정, 팬 메모 화면입니다."""

from contextlib import closing

import streamlit as st

import api_client


def show_chat(idol_number: int, name: str, token: str) -> None:
    path = f"/chat/{idol_number}/messages"
    turns = api_client.request("GET", path, token=token)
    if not turns:
        st.caption("아직 대화가 없어요.")

    for turn in turns:
        with st.chat_message("user"):
            st.text(turn["message"])
        with st.chat_message("assistant", avatar=":material/eco:"):
            st.text(turn["reply"])
            if photo := api_client.image_url(turn["photo_url"]):
                st.image(photo, width=360)

    input_slot = st.empty()
    revision_key = f"chat_input_revision_{idol_number}"
    revision = st.session_state.get(revision_key, 0)
    message = input_slot.chat_input(
        f"{name}에게 말 걸기",
        key=f"chat_input_{idol_number}_{revision}",
        disabled=st.session_state.get("chat_busy", False),
    )
    if not message or not message.strip() or st.session_state.get("chat_busy"):
        return

    message = message.strip()
    st.session_state["chat_busy"] = True
    try:
        input_slot.chat_input("응답을 기다리는 중", disabled=True, key=f"chat_pending_{idol_number}")
        with st.chat_message("user"):
            st.text(message)
        with st.chat_message("assistant", avatar=":material/eco:"):
            notice = st.empty()
            reply_slot = st.empty()
            notice.info("답변을 기다리고 있어요…")
            reply: list[str] = []
            try:
                with closing(api_client.stream_chat(idol_number, token, message)) as events:
                    for event, data in events:
                        if event == "tool_start":
                            notice.info(data["message"])
                        elif event == "text_delta":
                            notice.empty()
                            reply.append(data["text"])
                            reply_slot.text("".join(reply))
                        else:
                            notice.empty()
                            if photo := api_client.image_url(data["photo_url"]):
                                st.image(photo, width=360)
            except api_client.ApiError as error:
                notice.empty()
                if error.status == 401:
                    raise
                st.warning(str(error))
                st.button("대화 기록 새로 확인", key=f"refresh_chat_{idol_number}")
    finally:
        st.session_state["chat_busy"] = False

    # 다음 제출에서 같은 입력 키를 읽도록 저장하고, 현재 화면에서도 입력을 다시 엽니다.
    st.session_state[revision_key] = revision + 1
    input_slot.chat_input(f"{name}에게 말 걸기", key=f"chat_input_{idol_number}_{revision + 1}")


def show_schedules(idol_number: int) -> None:
    schedules = api_client.request("GET", "/schedules", params={"idol_number": idol_number})
    if not schedules:
        st.caption("등록된 일정이 없어요.")
        return

    st.caption("한국 시간 기준")
    st.dataframe(
        [
            {"일정": row["title"], "종류": row["kind"], "시작 시각": row["starts_at"].replace("T", " ")}
            for row in schedules
        ],
        hide_index=True,
        width="stretch",
    )


def show_memories(idol_number: int, token: str) -> None:
    memories = {
        entry["memory_number"]: entry["content"]
        for entry in api_client.request("GET", "/memories", token=token)
        if entry["idol_number"] == idol_number
    }
    if st.session_state.pop(f"memory_deleted_{idol_number}", False):
        st.success("메모를 삭제했어요.")
    if not memories:
        st.caption("이 아이돌이 기억해 둔 메모가 없어요.")
        return

    for content in memories.values():
        st.text(content)

    with st.form(f"delete_memory_{idol_number}", clear_on_submit=True):
        memory_number = st.selectbox(
            "지울 메모", list(memories), format_func=memories.__getitem__,
            index=None, placeholder="메모를 골라 주세요",
        )
        if st.form_submit_button("선택한 메모 삭제"):
            if memory_number is None:
                st.info("지울 메모를 먼저 골라 주세요.")
                return
            try:
                api_client.request("DELETE", f"/memories/{memory_number}", token=token)
            except api_client.ApiError as error:
                if error.status == 401:
                    raise
                st.error(str(error))
            else:
                st.session_state[f"memory_deleted_{idol_number}"] = True
                st.rerun()


st.title("팬 페이지")
token = st.session_state["token"]
idols = {idol["idol_number"]: idol["name"] for idol in api_client.request("GET", "/idols")}
if not idols:
    st.info("선택할 아이돌이 없어요.")
    st.stop()

idol_numbers = list(idols)
idol_number = st.selectbox(
    "아이돌", idol_numbers, index=idol_numbers.index(4) if 4 in idols else 0,
    format_func=idols.__getitem__, key="fan_idol",
)
profile = api_client.request("GET", f"/idols/{idol_number}")
name = profile["name"]

portrait, identity = st.columns([1, 3], vertical_alignment="center")
with portrait:
    if photo := api_client.image_url(profile["image_url"]):
        st.image(photo, width=220)
with identity:
    st.header(name)
    st.text(profile["world"])
    st.text(profile["catchphrase"])

chat, schedules, memories = st.tabs(["대화", "일정", "내 메모"])
with chat:
    show_chat(idol_number, name, token)
with schedules:
    show_schedules(idol_number)
with memories:
    show_memories(idol_number, token)
