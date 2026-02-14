import streamlit as st
import pandas as pd
import sqlite3
import os
import plotly.express as px
from fpdf import FPDF
from datetime import date, datetime, timedelta
from PIL import Image

# 1. CONFIGURATION DE LA PAGE
st.set_page_config(page_title="Les Brocs de Charlotte", layout="wide", page_icon="🪑")

if not os.path.exists("photos_meubles"):
    os.makedirs("photos_meubles")

# 2. CONNEXION ET STRUCTURE DE LA BASE
conn = sqlite3.connect('compta_meubles.db')
c = conn.cursor()

c.execute('''CREATE TABLE IF NOT EXISTS inventaire
             (
                 id
                 INTEGER
                 PRIMARY
                 KEY
                 AUTOINCREMENT,
                 nom
                 TEXT,
                 categorie
                 TEXT,
                 statut
                 TEXT,
                 cout_total
                 REAL,
                 date_entree
                 TEXT,
                 photo
                 TEXT,
                 temps_passe
                 REAL
                 DEFAULT
                 0,
                 cout_materiaux
                 REAL
                 DEFAULT
                 0,
                 type_projet
                 TEXT
                 DEFAULT
                 'Achat/Revente'
             )''')

c.execute('''CREATE TABLE IF NOT EXISTS ventes
             (
                 id_vente
                 INTEGER
                 PRIMARY
                 KEY
                 AUTOINCREMENT,
                 id_meuble
                 INTEGER,
                 nom_meuble
                 TEXT,
                 prix_vente_final
                 REAL,
                 date_vente
                 TEXT,
                 id_client
                 INTEGER,
                 plateforme
                 TEXT,
                 marge_nette
                 REAL
             )''')

c.execute('''CREATE TABLE IF NOT EXISTS depenses
             (
                 id_depense
                 INTEGER
                 PRIMARY
                 KEY
                 AUTOINCREMENT,
                 date
                 TEXT,
                 categorie
                 TEXT,
                 montant_ttc
                 REAL
             )''')

c.execute('''CREATE TABLE IF NOT EXISTS clients
             (
                 id_client
                 INTEGER
                 PRIMARY
                 KEY
                 AUTOINCREMENT,
                 nom_client
                 TEXT,
                 email
                 TEXT,
                 telephone
                 TEXT
             )''')

c.execute('''CREATE TABLE IF NOT EXISTS devis
             (
                 id_devis
                 INTEGER
                 PRIMARY
                 KEY
                 AUTOINCREMENT,
                 nom_projet
                 TEXT,
                 montant
                 REAL,
                 date_devis
                 TEXT,
                 id_client
                 INTEGER,
                 details
                 TEXT
             )''')

try:
    c.execute("ALTER TABLE inventaire ADD COLUMN type_projet TEXT DEFAULT 'Achat/Revente'")
except:
    pass
conn.commit()


# --- FONCTIONS PDF ---
def generer_facture(vente_data, client_nom):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 20)
    pdf.cell(200, 20, "LES BROCS DE CHARLOTTE", ln=True, align='C')
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(200, 10, f"Facture N° {vente_data['id_vente']}", ln=True, align='C')
    pdf.ln(10)
    pdf.set_font("Arial", '', 12)
    pdf.cell(100, 10, f"Date : {vente_data['date_vente']}")
    pdf.cell(100, 10, f"Client : {client_nom}", ln=True, align='R')
    pdf.ln(10)
    pdf.set_fill_color(240, 240, 240)
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(140, 10, "Designation", 1, 0, 'L', True)
    pdf.cell(50, 10, "Total TTC", 1, 1, 'C', True)
    pdf.set_font("Arial", '', 12)
    pdf.cell(140, 15, f"{vente_data['nom_meuble']}", 1)
    pdf.cell(50, 15, f"{vente_data['prix_vente_final']} Euros", 1, 1, 'C')
    pdf.ln(20)
    pdf.set_font("Arial", 'I', 10)
    pdf.multi_cell(0, 10, "Merci pour votre achat chez Les Brocs de Charlotte !", align='C')

    # MODIFICATION ICI POUR LA COMPATIBILITÉ MOBILE/CLOUD
    output = pdf.output(dest='S')
    if isinstance(output, str):
        return output.encode('latin-1')
    return bytes(output)


def generer_devis_pdf(devis_data, client_nom):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 20)
    pdf.cell(200, 20, "LES BROCS DE CHARLOTTE", ln=True, align='C')
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(200, 10, f"DEVIS N° {devis_data['id_devis']}", ln=True, align='C')
    pdf.ln(10)
    pdf.set_font("Arial", '', 12)
    pdf.cell(100, 10, f"Date : {devis_data['date_devis']}")
    pdf.cell(100, 10, f"Client : {client_nom}", ln=True, align='R')
    validite = (datetime.strptime(devis_data['date_devis'], '%Y-%m-%d') + timedelta(days=30)).strftime('%d/%m/%Y')
    pdf.cell(200, 10, f"Offre valable jusqu'au : {validite}", ln=True)
    pdf.ln(10)
    pdf.set_fill_color(240, 240, 240)
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(140, 10, "Prestation de renovation", 1, 0, 'L', True)
    pdf.cell(50, 10, "Prix TTC", 1, 1, 'C', True)
    pdf.set_font("Arial", '', 12)
    pdf.cell(140, 15, f"{devis_data['nom_projet']}", 1)
    pdf.cell(50, 15, f"{devis_data['montant']} Euros", 1, 1, 'C')
    if devis_data['details']:
        pdf.ln(10)
        pdf.set_font("Arial", 'B', 10)
        pdf.cell(200, 10, "Details des travaux :", ln=True)
        pdf.set_font("Arial", '', 10)
        pdf.multi_cell(0, 5, devis_data['details'])
    pdf.ln(20)
    pdf.set_font("Arial", 'I', 10)
    pdf.multi_cell(0, 10, "En attente de votre accord, bien cordialement.\nLes Brocs de Charlotte", align='C')

    # MODIFICATION ICI AUSSI
    output = pdf.output(dest='S')
    if isinstance(output, str):
        return output.encode('latin-1')
    return bytes(output)


# --- INTERFACE ---
st.title("🪑 Les Brocs de Charlotte")

tabs = st.tabs(["📊 Dashboard", "📦 Atelier & Stock", "💰 Ventes", "📝 Devis", "👥 Clients", "💸 Dépenses"])

# --- 1. DASHBOARD ---
with tabs[0]:
    st.header("Analyses et Rémunération")
    df_v = pd.read_sql_query("SELECT * FROM ventes", conn)
    df_inv_all = pd.read_sql_query("SELECT * FROM inventaire", conn)
    df_dep_all = pd.read_sql_query("SELECT * FROM depenses", conn)

    annees = sorted(list(
        set([datetime.now().year] + (pd.to_datetime(df_v['date_vente']).dt.year.tolist() if not df_v.empty else []))),
                    reverse=True)
    c1, c2 = st.columns(2)
    an_sel = c1.selectbox("Année", annees)
    liste_mois = {1: "Janvier", 2: "Février", 3: "Mars", 4: "Avril", 5: "Mai", 6: "Juin", 7: "Juillet", 8: "Août",
                  9: "Septembre", 10: "Octobre", 11: "Novembre", 12: "Décembre"}
    m_sel = c2.selectbox("Mois", list(liste_mois.keys()), format_func=lambda x: liste_mois[x],
                         index=datetime.now().month - 1)

    if not df_v.empty:
        df_v['date_vente'] = pd.to_datetime(df_v['date_vente'])
        df_m = df_v[(df_v['date_vente'].dt.year == an_sel) & (df_v['date_vente'].dt.month == m_sel)]

        dep_m = 0
        if not df_dep_all.empty:
            df_dep_all['date'] = pd.to_datetime(df_dep_all['date'])
            dep_m = df_dep_all[(df_dep_all['date'].dt.year == an_sel) & (df_dep_all['date'].dt.month == m_sel)][
                'montant_ttc'].sum()

        ids_v = df_m['id_meuble'].tolist()
        t_m = df_inv_all[df_inv_all['id'].isin(ids_v)]['temps_passe'].sum()
        m_n_v = df_m['marge_nette'].sum()
        b_r = m_n_v - dep_m

        st.write(f"### 📈 Résultats de {liste_mois[m_sel]} {an_sel}")
        k1, k2, k3 = st.columns(3)
        k1.metric("CA Mensuel", f"{df_m['prix_vente_final'].sum():,.2f} €")
        k2.metric("Marge Nette", f"{m_n_v:,.2f} €")
        k3.metric("Bénéfice Net Réel", f"{b_r:,.2f} €")

        st.divider()
        st.subheader("💰 Calculateur de Salaire")
        cs1, cs2 = st.columns(2)
        p_h = t_m * 25
        rel = b_r - p_h if b_r > p_h else 0
        total_c = p_h + (rel * 0.60)
        cs1.success(f"**Salaire Charlotte : {total_c:,.2f} €**")
        cs1.write(f"- Dont heures (25€/h) : {p_h:,.2f} € ({t_m}h)")
        cs1.write(f"- Dont bonus (60%) : {(rel * 0.60):,.2f} €")
        cs2.warning(f"**Part Entreprise (40%) : {rel * 0.40:,.2f} €**")

        st.divider()
        st.subheader(f"📊 Évolution du CA en {an_sel}")
        df_an = df_v[df_v['date_vente'].dt.year == an_sel].copy()
        df_an['mois_num'] = df_an['date_vente'].dt.month
        ca_mens = df_an.groupby('mois_num')['prix_vente_final'].sum().reset_index()
        all_months = pd.DataFrame({'mois_num': range(1, 13)})
        ca_mens = pd.merge(all_months, ca_mens, on='mois_num', how='left').fillna(0)
        ca_mens['nom_mois'] = ca_mens['mois_num'].map(liste_mois)
        fig = px.bar(ca_mens, x='nom_mois', y='prix_vente_final', text_auto='.2f', color_discrete_sequence=['#d4a373'])
        fig.update_layout(xaxis={'categoryorder': 'array', 'categoryarray': list(liste_mois.values())})
        st.plotly_chart(fig, use_container_width=True)

# --- 2. ATELIER & STOCK ---
with tabs[1]:
    st.header("📦 Suivi du Stock et Prestations")
    with st.expander("➕ Ajouter un nouveau projet"):
        with st.form("new_meuble_form"):
            col1, col2 = st.columns(2)
            n_m = col1.text_input("Nom du meuble / Intitulé projet")
            type_p = col1.selectbox("Type de projet", ["Achat/Revente", "Prestation Client"])
            cat_m = col1.selectbox("Catégorie", ["Commode", "Table", "Assise", "Armoire", "Bureau", "Déco", "Autre"])
            d_achat = col1.date_input("Date d'entrée", value=date.today())
            p_achat = col2.number_input("Coût d'achat initial (€) - Mettre 0 si Prestation", min_value=0.0)
            img_file = col2.file_uploader("Photo", type=['jpg', 'jpeg', 'png'])
            if st.form_submit_button("Enregistrer le projet"):
                img_path = ""
                if img_file:
                    img_path = f"photos_meubles/{n_m.replace(' ', '_')}_{d_achat}.jpg"
                    with open(img_path, "wb") as f: f.write(img_file.getbuffer())
                final_achat = 0.0 if type_p == "Prestation Client" else p_achat
                c.execute(
                    "INSERT INTO inventaire (nom, categorie, statut, cout_total, date_entree, photo, type_projet) VALUES (?,?,?,?,?,?,?)",
                    (n_m, cat_m, "À rénover", final_achat, str(d_achat), img_path, type_p))
                conn.commit();
                st.rerun()

    st.divider()
    df_s = pd.read_sql_query("SELECT * FROM inventaire WHERE statut != 'Vendu'", conn)
    for idx, row in df_s.iterrows():
        with st.container(border=True):
            col_img, col_info, col_edit = st.columns([1, 2, 2])
            if row['photo'] and os.path.exists(row['photo']): col_img.image(row['photo'], width=150)
            total_investi = row['cout_total'] + (row['cout_materiaux'] if row['cout_materiaux'] else 0.0)
            col_info.subheader(row['nom'])
            col_info.write(f"🏷️ **Type :** `{row['type_projet']}` | **Statut :** `{row['statut']}`")
            col_info.write(f"**💰 Achat :** {row['cout_total']:.2f} € | **🎨 Matériaux :** {row['cout_materiaux']:.2f} €")
            col_info.write(f"**🕒 Temps passé :** {row['temps_passe']} h")
            col_info.write(f"**📊 TOTAL INVESTI :** {total_investi:.2f} €")
            with col_edit:
                st.write("**Mise à jour atelier**")
                statuts_possibles = ["À rénover", "En cours", "Terminé / En vente"]
                current_st_idx = statuts_possibles.index(row['statut']) if row['statut'] in statuts_possibles else 0
                new_st = st.selectbox("Nouveau Statut", statuts_possibles, index=current_st_idx, key=f"st_{row['id']}")
                c_s1, c_s2 = st.columns(2)
                t_p = c_s1.number_input("+ Heures", min_value=0.0, step=0.5, key=f"t_{row['id']}")
                m_p = c_s2.number_input("+ Matériaux (€)", min_value=0.0, step=1.0, key=f"m_{row['id']}")
                if st.button("Sauvegarder", key=f"btn_{row['id']}", use_container_width=True):
                    c.execute(
                        "UPDATE inventaire SET statut=?, temps_passe=temps_passe+?, cout_materiaux=cout_materiaux+? WHERE id=?",
                        (new_st, t_p, m_p, row['id']))
                    conn.commit();
                    st.rerun()

# --- 3. VENTES ---
with tabs[2]:
    st.header("💰 Ventes et Encaissements")
    df_dispo = pd.read_sql_query(
        "SELECT id, nom, (cout_total + cout_materiaux) as cout FROM inventaire WHERE statut != 'Vendu'", conn)
    df_cl = pd.read_sql_query("SELECT id_client, nom_client FROM clients", conn)
    if not df_dispo.empty and not df_cl.empty:
        with st.form("form_vente"):
            c1, c2 = st.columns(2)
            m_sel = c1.selectbox("Projet terminé", df_dispo['nom'].tolist())
            cl_sel = c1.selectbox("Client", df_cl['nom_client'].tolist())
            d_v = c1.date_input("Date de vente", value=date.today())
            p_v = c2.number_input("Prix final TTC (€)", min_value=0.0)
            plat = c2.selectbox("Canal de vente", ["Instagram", "Leboncoin", "Boutique", "Direct"])
            urs = c2.checkbox("URSSAF (12.3%)", value=True)
            if st.form_submit_button("Valider l'encaissement"):
                info = df_dispo[df_dispo['nom'] == m_sel].iloc[0]
                m_n = p_v - info['cout'] - (p_v * 0.123 if urs else 0)
                c.execute(
                    "INSERT INTO ventes (id_meuble, nom_meuble, prix_vente_final, date_vente, id_client, plateforme, marge_nette) VALUES (?,?,?,?,?,?,?)",
                    (int(info['id']), m_sel, p_v, str(d_v),
                     int(df_cl[df_cl['nom_client'] == cl_sel].iloc[0]['id_client']), plat, m_n))
                c.execute("UPDATE inventaire SET statut='Vendu' WHERE id=?", (int(info['id']),))
                conn.commit();
                st.rerun()
    st.divider()
    df_hist = pd.read_sql_query(
        "SELECT v.*, c.nom_client FROM ventes v JOIN clients c ON v.id_client = c.id_client ORDER BY v.id_vente DESC",
        conn)
    for _, row_v in df_hist.iterrows():
        with st.container(border=True):
            cv1, cv2 = st.columns([4, 1])
            cv1.write(
                f"**{row_v['date_vente']}** - {row_v['nom_meuble']} ({row_v['plateforme']}) | Client : {row_v['nom_client']} | **{row_v['prix_vente_final']} €**")
            pdf_f = generer_facture(row_v, row_v['nom_client'])
            cv2.download_button("📥 Facture", data=pdf_f, file_name=f"Facture_{row_v['nom_meuble']}.pdf",
                                key=f"f{row_v['id_vente']}")

# --- 4. DEVIS ---
with tabs[3]:
    st.header("📝 Gestion des Devis")
    df_cl = pd.read_sql_query("SELECT id_client, nom_client FROM clients", conn)
    with st.expander("➕ Créer un nouveau Devis"):
        if not df_cl.empty:
            with st.form("new_devis_full"):
                d1, d2 = st.columns(2)
                d_n = d1.text_input("Objet du devis")
                d_c = d1.selectbox("Client", df_cl['nom_client'].tolist())
                d_m = d2.number_input("Montant estimé (€)", min_value=0.0)
                d_date = d2.date_input("Date du devis", value=date.today())
                d_desc = st.text_area("Détails de la prestation")
                if st.form_submit_button("Enregistrer Devis"):
                    id_c = int(df_cl[df_cl['nom_client'] == d_c].iloc[0]['id_client'])
                    c.execute(
                        "INSERT INTO devis (nom_projet, montant, date_devis, id_client, details) VALUES (?,?,?,?,?)",
                        (d_n, d_m, str(d_date), id_c, d_desc))
                    conn.commit();
                    st.rerun()
    df_devis_list = pd.read_sql_query(
        "SELECT d.*, c.nom_client FROM devis d JOIN clients c ON d.id_client = c.id_client ORDER BY d.id_devis DESC",
        conn)
    for _, row_d in df_devis_list.iterrows():
        with st.container(border=True):
            cd1, cd2 = st.columns([4, 1])
            cd1.write(
                f"**Devis N°{row_d['id_devis']}** - {row_d['nom_projet']} | Client : {row_d['nom_client']} | **{row_d['montant']} €**")
            pdf_dev = generer_devis_pdf(row_d, row_d['nom_client'])
            cd2.download_button("📥 Devis PDF", data=pdf_dev, file_name=f"Devis_{row_d['nom_projet']}.pdf",
                                key=f"d_{row_d['id_devis']}")

# --- 5. CLIENTS (RESTAURATION FORMULAIRE) ---
with tabs[4]:
    st.header("👥 Gestion des Clients")
    with st.form("add_client_full"):
        c1, c2, c3 = st.columns(3)
        nom_c = c1.text_input("Nom & Prénom")
        mail_c = c2.text_input("Email")
        tel_c = c3.text_input("Téléphone")
        if st.form_submit_button("Ajouter le client"):
            if nom_c:
                c.execute("INSERT INTO clients (nom_client, email, telephone) VALUES (?,?,?)", (nom_c, mail_c, tel_c))
                conn.commit();
                st.rerun()
            else:
                st.error("Le nom est obligatoire.")
    st.divider()
    df_clients_all = pd.read_sql_query("SELECT * FROM clients ORDER BY id_client DESC", conn)
    st.dataframe(df_clients_all, use_container_width=True)

# --- 6. DEPENSES (RESTAURATION FORMULAIRE) ---
with tabs[5]:
    st.header("💸 Gestion des Dépenses")
    with st.form("add_dep_full"):
        d1, d2, d3 = st.columns(3)
        date_d = d1.date_input("Date de la dépense", value=date.today())
        mnt_d = d2.number_input("Montant TTC (€)", min_value=0.0)
        cat_d = d3.text_input("Objet / Catégorie")
        if st.form_submit_button("Enregistrer la dépense"):
            if mnt_d > 0:
                c.execute("INSERT INTO depenses (date, categorie, montant_ttc) VALUES (?,?,?)",
                          (str(date_d), cat_d, mnt_d))
                conn.commit();
                st.rerun()
    st.divider()
    df_dep_all_list = pd.read_sql_query("SELECT * FROM depenses ORDER BY date DESC", conn)
    st.dataframe(df_dep_all_list, use_container_width=True)