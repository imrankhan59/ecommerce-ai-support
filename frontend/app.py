"""NovaCart customer support interface."""

import httpx
from nicegui import app, ui

from frontend.api_client import api_client
from frontend.config import settings


def logout():
    """Clear the customer's frontend session."""

    app.storage.user.pop("access_token", None)
    ui.navigate.to("/")


@ui.page("/")
def login_page():
    """Display the customer login page."""

    if app.storage.user.get("access_token"):
        ui.navigate.to("/chat")
        return

    ui.query("body").classes("bg-slate-900")

    async def handle_login():
        if not email.value or not password.value:
            ui.notify(
                "Please enter your email and password.",
                type="warning",
            )
            return

        login_button.disable()
        spinner.set_visibility(True)

        try:
            result = await api_client.login(
                email=email.value.strip(),
                password=password.value,
            )

            app.storage.user["access_token"] = result["access_token"]

            password.value = ""

            ui.navigate.to("/chat")

        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 401:
                ui.notify(
                    "Invalid email or password.",
                    type="negative",
                )
            else:
                ui.notify(
                    "Unable to sign in. Please try again.",
                    type="negative",
                )

        except httpx.RequestError:
            ui.notify(
                "Unable to connect to the server.",
                type="negative",
            )

        finally:
            login_button.enable()
            spinner.set_visibility(False)

    with ui.column().classes(
        "w-full min-h-screen items-center justify-center"
    ):
        with ui.card().classes(
            "w-full max-w-md p-8 rounded-2xl shadow-2xl"
        ):
            with ui.column().classes(
                "w-full items-center gap-2 mb-6"
            ):
                ui.icon("support_agent").classes(
                    "text-5xl text-blue-600"
                )

                ui.label("NovaCart").classes(
                    "text-3xl font-bold text-slate-900"
                )

                ui.label("AI Customer Support").classes(
                    "text-sm text-slate-500"
                )

            ui.separator()

            ui.label("Welcome back").classes(
                "text-2xl font-semibold text-slate-800 mt-4"
            )

            ui.label(
                "Sign in to access your personal AI assistant."
            ).classes("text-sm text-slate-500 mb-4")

            email = ui.input(
                label="Email address",
                placeholder="Enter your email",
            ).props("outlined type=email").classes("w-full")

            password = ui.input(
                label="Password",
                placeholder="Enter your password",
                password=True,
                password_toggle_button=True,
            ).props("outlined").classes("w-full")

            login_button = ui.button(
                "Sign in",
                icon="login",
                on_click=handle_login,
            ).props("unelevated no-caps").classes(
                "w-full h-12 bg-blue-600 text-white "
                "rounded-lg mt-4 text-base"
            )

            password.on("keydown.enter", handle_login)

            spinner = ui.spinner(size="lg")
            spinner.set_visibility(False)

            with ui.row().classes(
                "w-full justify-center items-center mt-4 gap-1"
            ):
                ui.icon("lock").classes(
                    "text-slate-400 text-sm"
                )

                ui.label("Secure customer access").classes(
                    "text-xs text-slate-400"
                )

        ui.label(
            "© 2026 NovaCart | AI Customer Support"
        ).classes("text-sm text-slate-400 mt-6")


@ui.page("/chat")
async def chat_page():
    """Display authenticated customer conversations."""

    token = app.storage.user.get("access_token")

    if not token:
        ui.navigate.to("/")
        return

    conversation_id = None
    processing = False
    history_loaded = False

    ui.query("body").classes("bg-slate-100")

    def display_message(role: str, content: str):
        """Render customer and assistant messages."""

        is_customer = role == "user"

        with messages:
            with ui.row().classes(
                "w-full items-start gap-3 "
                + (
                    "justify-end"
                    if is_customer
                    else "justify-start"
                )
            ):
                if not is_customer:
                    with ui.avatar(
                        color="blue-7",
                        text_color="white",
                    ).classes("w-10 h-10"):
                        ui.icon("smart_toy", size="24px")

                with ui.column().classes(
                    "max-w-[80%] gap-1 min-w-0 "
                    + (
                        "items-end"
                        if is_customer
                        else "items-start"
                    )
                ):
                    ui.label(
                        "You" if is_customer else "NovaCart Assistant"
                    ).classes(
                        "text-xs font-semibold text-slate-500"
                    )

                    with ui.card().classes(
                        "px-5 py-3 rounded-2xl shadow-none "
                        "max-w-full "
                        + (
                            "bg-blue-700 text-white"
                            if is_customer
                            else "bg-white text-slate-800 "
                                 "border border-slate-200"
                        )
                    ):
                        if is_customer:
                            ui.label(content).classes(
                                "whitespace-pre-wrap break-all"
                            )
                        else:
                            ui.markdown(content).classes(
                                "text-sm leading-relaxed "
                                "break-words max-w-full"
                            )

                if is_customer:
                    with ui.avatar(
                        color="blue-grey-8",
                        text_color="white",
                    ).classes("w-10 h-10"):
                        ui.icon("person", size="24px")

        scroll_area.scroll_to(percent=1.0)

    async def load_history():
        """Restore the customer's existing conversation."""

        nonlocal conversation_id, history_loaded

        loading_text.set_text("Loading your conversation...")
        spinner.set_visibility(True)

        try:
            result = await api_client.get_history(token)

            conversation_id = result["conversation_id"]

            messages.clear()

            for message in result["messages"]:
                display_message(
                    role=message["role"],
                    content=message["content"],
                )

            if not result["messages"]:
                display_message(
                    "assistant",
                    "Hello! Welcome to NovaCart.\n\n"
                    "I can help you with:\n\n"
                    "- Viewing your recent orders\n"
                    "- Tracking an order\n"
                    "- Checking delivery status\n"
                    "- Understanding delivery delays\n\n"
                    "How can I help you today?",
                )

            history_loaded = True

            message_input.enable()
            send_button.enable()

        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 401:
                logout()
            else:
                ui.notify(
                    "Unable to load conversation history. "
                    "Please refresh the page.",
                    type="negative",
                )

        except httpx.RequestError:
            ui.notify(
                "Unable to connect to the backend.",
                type="negative",
            )

        finally:
            spinner.set_visibility(False)

    async def send_message():
        """Send a customer message to the backend agent."""

        nonlocal conversation_id, processing, history_loaded

        if processing or not history_loaded:
            return

        if app.storage.user.get("access_token") != token:
            ui.navigate.to("/")
            return

        text = (message_input.value or "").strip()

        if not text:
            return

        processing = True

        message_input.disable()
        send_button.disable()
        logout_button.disable()

        loading_text.set_text("NovaCart is processing your request...")
        spinner.set_visibility(True)

        try:
            result = await api_client.send_message(
                token=token,
                message=text,
            )

            if app.storage.user.get("access_token") != token:
                ui.navigate.to("/")
                return

            new_conversation_id = result["conversation_id"]

            if conversation_id != new_conversation_id:
                messages.clear()

                if conversation_id is not None:
                    ui.notify(
                        "Previous conversation expired. "
                        "A new conversation has started.",
                        type="info",
                    )

            conversation_id = new_conversation_id

            display_message("user", text)

            display_message(
                "assistant",
                result["response"],
            )

            message_input.value = ""

        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code

            if status == 401:
                logout()

            elif status == 409:
                ui.notify(
                    "Another request is processing. Please wait.",
                    type="warning",
                )

            elif status == 400:
                ui.notify(
                    "Invalid message. Please check your input.",
                    type="warning",
                )

            elif status == 422:
                display_message("user", text)

                display_message(
                    "assistant",
                    "Your request could not be accepted. "
                    "Please ask a supported customer service question.",
                )

                message_input.value = ""

            else:
                history_loaded = False

                ui.notify(
                    "Unable to process your message. "
                    "Refresh the page before retrying.",
                    type="negative",
                )

        except httpx.RequestError:
            history_loaded = False

            ui.notify(
                "Connection failed. "
                "Refresh the page before retrying.",
                type="negative",
            )

        finally:
            processing = False

            if history_loaded:
                message_input.enable()
                send_button.enable()

            logout_button.enable()
            spinner.set_visibility(False)

    # --------------------------------------------------
    # Application header
    # --------------------------------------------------

    with ui.header().classes(
        "bg-slate-900 text-white px-6 py-3 "
        "items-center justify-between shadow-md"
    ):
        with ui.row().classes("items-center gap-3"):
            with ui.avatar(
                color="blue-6",
                text_color="white",
            ):
                ui.icon("support_agent", size="26px")

            with ui.column().classes("gap-0"):
                ui.label("NovaCart").classes(
                    "text-xl font-bold tracking-wide"
                )

                ui.label("Customer Support").classes(
                    "text-xs text-slate-400"
                )

        logout_button = ui.button(
            "Sign out",
            icon="logout",
            on_click=logout,
        ).props("flat no-caps color=white")

    # --------------------------------------------------
    # Main chat container
    # --------------------------------------------------

    with ui.column().classes(
        "w-full max-w-5xl mx-auto gap-4 px-4 py-4"
    ):
        # Assistant information

        with ui.row().classes(
            "w-full items-center justify-between"
        ):
            with ui.column().classes("gap-1"):
                ui.label("Support Assistant").classes(
                    "text-2xl font-bold text-slate-900"
                )

                ui.label(
                    "Your personal assistant for orders and delivery."
                ).classes("text-sm text-slate-500")

            with ui.row().classes(
                "items-center gap-2 bg-blue-50 "
                "rounded-full px-3 py-1"
            ):
                ui.icon("smart_toy").classes("text-blue-600")

                ui.label("AI Assistant").classes(
                    "text-xs font-medium text-blue-700"
                )

        # Conversation panel

        with ui.card().classes(
            "w-full p-0 gap-0 rounded-2xl "
            "border border-slate-200 shadow-sm overflow-hidden"
        ):
            # Conversation header

            with ui.row().classes(
                "w-full items-center gap-2 px-5 py-3 bg-white"
            ):
                ui.icon("forum").classes("text-slate-500")

                ui.label("Conversation").classes(
                    "text-sm font-semibold text-slate-700"
                )

                ui.space()

                ui.icon("lock").classes("text-slate-400")

                ui.label("Personal session").classes(
                    "text-xs text-slate-500"
                )

            ui.separator()

            # Message history

            with ui.scroll_area().classes(
                "w-full h-[55vh] bg-slate-50"
            ) as scroll_area:
                messages = ui.column().classes(
                    "w-full gap-6 p-5"
                )

            # Loading indicator

            with ui.row().classes(
                "w-full justify-center items-center "
                "bg-slate-50 py-3 gap-3"
            ) as spinner:
                ui.spinner(
                    size="sm",
                    color="blue-6",
                )

                loading_text = ui.label(
                    "Processing your request..."
                ).classes("text-sm text-slate-500")

            spinner.set_visibility(False)

            ui.separator()

            # Message composer

            with ui.column().classes(
                "w-full bg-white p-4 gap-2"
            ):
                with ui.row().classes(
                    "w-full items-center gap-3"
                ):
                    message_input = ui.input(
                        placeholder=(
                            "Ask about your orders or delivery..."
                        ),
                    ).props(
                        "outlined rounded maxlength=4000"
                    ).classes("flex-grow min-w-0")

                    send_button = ui.button(
                        "Send",
                        icon="send",
                        on_click=send_message,
                    ).props("unelevated no-caps").classes(
                        "h-14 px-5 rounded-xl "
                        "bg-blue-700 text-white"
                    )

                    message_input.on(
                        "keydown.enter",
                        send_message,
                    )

                ui.label(
                    "Press Enter to send your message"
                ).classes("text-xs text-slate-400")

        # Footer

        with ui.column().classes(
            "w-full items-center gap-1"
        ):
            ui.label(
                "AI-generated responses may contain mistakes. "
                "Please verify important information."
            ).classes("text-xs text-slate-500 text-center")

            ui.label(
                "© 2026 NovaCart | Customer Support"
            ).classes("text-xs text-slate-400")

    message_input.disable()
    send_button.disable()

    await load_history()


if __name__ == "__main__":
    ui.run(
        title="NovaCart AI Support",
        host="127.0.0.1",
        port=8001,
        storage_secret=settings.storage_secret,
        reload=False,
    )