import streamlit as st

st.title("✅ ¡Streamlit funciona!")
st.write("Si puedes ver este mensaje en tu navegador, el paquete está instalado correctamente.")

if st.button("Haz clic aquí"):
    st.balloons()
    st.success("¡Todo listo!")
