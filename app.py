import streamlit as st
from supabase import create_client, Client
import datetime
import requests
import pandas as pd

# --- 1. КОНФИГУРАЦИЯ ---
# Вставь сюда свои данные из Supabase
SUPABASE_URL = "https://vwbdaizxjpdedanjpkyk.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InZ3YmRhaXp4anBkZWRhbmpwa3lrIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzMxNjU5NjcsImV4cCI6MjA4ODc0MTk2N30.x64TZV37jM4l6Mg4Cf1NrefOi_47kYv4_OByXiXZq7M"
# Данные Telegram
TG_TOKEN = "8601324963:AAG56qAbiC1X5a03nBIC2WLRMRjMrH_L0O8"
MY_CHAT_ID = "6932421968"

# Инициализация Supabase
try:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
except Exception as e:
    st.error(f"Ошибка подключения к базе: {e}")

# Настройка страницы
st.set_page_config(page_title="ЮМ Cosmetology", page_icon="💉", layout="wide")

# Дизайн
st.markdown("""
    <style>
    .stApp { background-color: #fdfaf0; }
    .stButton>button { background-color: #D4AF37; color: white; border-radius: 8px; font-weight: bold; border: none; height: 3em; }
    .stMetric { background-color: white; border-radius: 10px; padding: 20px; border: 1px solid #D4AF37; }
    div[data-testid="stExpander"] { background-color: white; border-radius: 10px; }
    </style>
    """, unsafe_allow_html=True)

# --- 2. ФУНКЦИОНАЛЬНЫЙ БЛОК ---

def send_tg_notification(text):
    """Отправка мгновенных уведомлений"""
    try:
        url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
        requests.post(url, data={"chat_id": MY_CHAT_ID, "text": text}, timeout=5)
    except:
        pass

def get_profile(auth_id):
    """Загрузка профиля из таблицы users"""
    res = supabase.table("users").select("*").eq("auth_id", auth_id).execute()
    return res.data[0] if res.data else None

# Состояние сессии
if 'user' not in st.session_state:
    st.session_state.user = None

# --- 3. БОКОВОЕ МЕНЮ ---
with st.sidebar:
    try:
        st.image("logo.png", use_container_width=True)
    except:
        st.title("ЮМ Cosmetology")
    
    st.divider()
    
    if st.session_state.user:
        st.write(f"👤 **{st.session_state.user['full_name']}**")
        st.write(f"📞 {st.session_state.user['phone']}")
        
        menu = ["🗓 Запись", "📸 Мои работы", "📞 Контакты"]
        if st.session_state.user['role'] == 'admin':
            menu.append("💎 Админ-панель")
        
        choice = st.radio("Навигация:", menu)
        
        if st.button("🚪 Выйти"):
            st.session_state.user = None
            st.rerun()
    else:
        choice = "Авторизация"

# --- 4. ЭКРАНЫ ПРИЛОЖЕНИЯ ---

if not st.session_state.user:
    st.title("Ю.M.Cosmetology")
    t1, t2 = st.tabs(["🔑 Вход", "📝 Регистрация"])
    
    with t1:
        l_ph = st.text_input("Телефон (без +)", placeholder="79963281874")
        l_ps = st.text_input("Пароль", type="password")
        if st.button("Войти в кабинет"):
            try:
                auth = supabase.auth.sign_in_with_password({"email": f"u{l_ph}@b.com", "password": l_ps})
                profile = get_profile(auth.user.id)
                if profile:
                    st.session_state.user = profile
                    st.rerun()
                else:
                    st.error("Профиль в базе не найден")
            except Exception as e:
                st.error("Неверный номер или пароль")

    with t2:
        r_name = st.text_input("Имя и Фамилия")
        r_ph = st.text_input("Номер телефона", placeholder="79963281874")
        r_ps = st.text_input("Пароль (от 6 символов)", type="password")
        if st.button("Зарегистрироваться"):
            try:
                c_phone = "".join(filter(str.isdigit, r_ph))
                # 1. Регистрация в Auth
                auth = supabase.auth.sign_up({"email": f"u{c_phone}@b.com", "password": r_ps})
                # 2. Создание профиля
                supabase.table("users").insert({
                    "auth_id": auth.user.id, "full_name": r_name, 
                    "phone": c_phone, "role": "client"
                }).execute()
                st.success("Успех! Теперь войдите")
                send_tg_notification(f"🌟 Новый клиент: {r_name}\n📱 {c_phone}")
            except Exception as e:
                st.error(f"Ошибка: {e}")

elif choice == "🗓 Запись":
    st.header("Запись на процедуру")
    
    # Прайс-лист для расчетов
    price_list = {
        "Увеличение губ": 12000,
        "Ботокс (одна зона)": 6000,
        "Мезотерапия": 5000,
        "Пилинг": 3500,
        "Контурная пластика": 15000
    }
    
    col_s, col_d = st.columns(2)
    with col_s:
        service = st.selectbox("Выберите процедуру:", list(price_list.keys()))
        st.info(f"Стоимость: **{price_list[service]} ₽**")
    
    with col_d:
        date = st.date_input("Дата визита", min_value=datetime.date.today())
    
    # Проверка выходных
    is_blocked = supabase.table("blocked_dates").select("*").eq("date", str(date)).execute()
    
    if is_blocked.data:
        st.error("На этот день запись закрыта. Мастер отдыхает или на обучении.")
    else:
        time = st.select_slider("Выберите время:", options=["10:00", "11:30", "13:00", "14:30", "16:00", "17:30", "19:00"])
        comment = st.text_area("Дополнительная информация (аллергии, пожелания)")
        
        if st.button("Записаться к Юлии"):
            try:
                supabase.table("appointments").insert({
                    "user_id": st.session_state.user['id'],
                    "service": service,
                    "price": price_list[service],
                    "date": str(date),
                    "time": time,
                    "comment": comment
                }).execute()
                
                # ТГ уведомление
                msg = f"✅ НОВАЯ ЗАПИСЬ!\n\n👤 {st.session_state.user['full_name']}\n📞 {st.session_state.user['phone']}\n💉 {service}\n📅 {date} в {time}\n💰 {price_list[service]} ₽"
                send_tg_notification(msg)
                
                st.balloons()
                st.success(f"Вы успешно записаны на {date} в {time}!")
            except Exception as e:
                st.error("Ошибка при записи. Попробуйте еще раз.")

elif choice == "💎 Админ-панель":
    st.title("Командный центр")
    
    tab_stat, tab_graph, tab_users = st.tabs(["💰 Финансы", "📅 График", "👥 Клиенты"])
    
    with tab_stat:
        # Аналитика из реальных данных
        apps_data = supabase.table("appointments").select("*").execute()
        df = pd.DataFrame(apps_data.data) if apps_data.data else pd.DataFrame()
        
        c1, c2, c3 = st.columns(3)
        if not df.empty:
            total_rev = df['price'].sum()
            count = len(df)
            c1.metric("Общая выручка", f"{total_rev} ₽")
            c2.metric("Всего процедур", count)
            c3.metric("Средний чек", f"{int(total_rev/count)} ₽")
            
            st.divider()
            st.write("📊 **Последние записи:**")
            st.dataframe(df[['date', 'time', 'service', 'price']].sort_values(by='date', ascending=False))
        else:
            st.info("Данных для аналитики пока нет.")

    with tab_graph:
        st.subheader("Управление выходными")
        b_date = st.date_input("Закрыть дату для записи", key="blocker")
        if st.button("Установить выходной"):
            supabase.table("blocked_dates").insert({"date": str(b_date)}).execute()
            st.success(f"Дата {b_date} заблокирована")
            
        st.divider()
        st.write("Список закрытых дат:")
        blocks = supabase.table("blocked_dates").select("*").execute()
        if blocks.data:
            for b in blocks.data:
                st.text(f"🚫 {b['date']}")

    with tab_users:
        st.subheader("База клиентов")
        clients = supabase.table("users").select("*").execute()
        if clients.data:
            st.table(pd.DataFrame(clients.data)[['full_name', 'phone', 'role']])

elif choice == "📸 Мои работы":
    st.header("Портфолио")
    st.write("Здесь будут ваши лучшие работы.")
    # Пример структуры галереи
    st.image("https://via.placeholder.com/400x300.png?text=Работа+1", caption="Увеличение губ")

elif choice == "📞 Контакты":
    st.header("Связь с мастером")
    st.write("📍 **Адрес:** г. Ваш_Город, ул. Косметологов, 12")
    st.write("📱 **Telegram:** @yulia_cosm")
    st.write("📞 **WhatsApp:** +7 996 328 18 74")
