from aiogram.fsm.state import  StatesGroup, State

class Questionnaire(StatesGroup):
    full_name = State()
    age = State()
    gender = State()
    profession = State()


class OrderState(StatesGroup):
    product = State()
    color = State()
    quantity = State()
    address = State()
    payment_method = State()



