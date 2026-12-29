"""아이돌 프로필, 대화, 일정, 팬 메모 화면입니다."""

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
    message = input_slot.chat_input(
        f"{name}에게 말 걸기",
        key=f"chat_input_{idol_number}",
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
        wants_photo = any(word in message for word in ("사진", "이미지", "그림", "그려", "셀카"))
        waiting = f"{name}이 사진을 준비하고 있어요…" if wants_photo else f"{name}이 답변을 준비하고 있어요…"
        with st.chat_message("assistant", avatar=":material/eco:"), st.spinner(waiting, show_time=True):
            api_client.request(
                "POST", path, token=token, data={"message": message}, timeout=api_client.CHAT_TIMEOUT,
            )
    except api_client.ApiTimeout:
        st.warning("응답 시간이 지났어요. 같은 요청을 보내기 전에 대화 기록을 새로 확인해 주세요.")
        st.button("대화 기록 새로 확인")
    except api_client.ApiError as error:
        if error.status == 401:
            raise
        st.error(str(error))
        st.button("대화 기록 새로 확인")
    else:
        st.rerun()
    finally:
        st.session_state["chat_busy"] = False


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
