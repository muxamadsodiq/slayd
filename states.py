from aiogram.fsm.state import State, StatesGroup


class StartStates(StatesGroup):
    choosing_lang = State()


class PresentationStates(StatesGroup):
    waiting_topic = State()
    waiting_language = State()
    waiting_slide_count = State()
    waiting_goal = State()
    waiting_words_per_slide = State()
    waiting_images = State()
    waiting_template = State()


class AiQuickStates(StatesGroup):
    waiting_topic = State()


class ManualPresentationStates(StatesGroup):
    waiting_topic = State()
    waiting_template = State()
    waiting_slide_count = State()
    waiting_slide_text = State()


class TextToSlidesStates(StatesGroup):
    waiting_text = State()
    waiting_words_per_slide = State()
    waiting_template = State()


class FileToSlidesStates(StatesGroup):
    waiting_file = State()
    waiting_slide_count = State()
    waiting_template = State()


class SupportStates(StatesGroup):
    waiting_message = State()


class SettingsStates(StatesGroup):
    choosing_lang = State()
