"""
DApp - Devine Nombre
Application Streamlit pour interagir avec le smart contract DevineNombre
Compatible avec Version 1, 2, 3 et 4 du contrat
"""

import streamlit as st
import json
from web3 import Web3
from eth_account import Account


def normalize_hex(value, label, expected_len=None, max_len=None):
    value_clean = "".join(value.split())
    hex_part = value_clean[2:] if value_clean.lower().startswith("0x") else value_clean
    if not hex_part or any(c not in "0123456789abcdefABCDEF" for c in hex_part):
        raise ValueError(
            f"{label} invalide: utilisez uniquement des caracteres hex (0-9, a-f)."
        )
    if expected_len is not None and len(hex_part) != expected_len:
        raise ValueError(f"{label} invalide: longueur attendue {expected_len} hex.")
    if max_len is not None and len(hex_part) > max_len:
        raise ValueError(f"{label} invalide: {max_len} hex max.")
    return "0x" + hex_part


# Configuration de la page
st.set_page_config(page_title="Devine Nombre - DApp", page_icon="🎲", layout="wide")

# CSS personnalisé - Thème sombre lisible
st.markdown(
    """
<style>
    .main-title {
        text-align: center;
        color: #FFD700;
        font-size: 3em;
        margin-bottom: 20px;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }
    .response-plus-grand {
        color: #FF6B6B;
        font-size: 1.8em;
        font-weight: bold;
        background-color: #3D2626;
        padding: 15px;
        border-radius: 10px;
        text-align: center;
    }
    .response-plus-petit {
        color: #4ECDC4;
        font-size: 1.8em;
        font-weight: bold;
        background-color: #1D3D3B;
        padding: 15px;
        border-radius: 10px;
        text-align: center;
    }
    .response-correct {
        color: #95E616;
        font-size: 1.8em;
        font-weight: bold;
        background-color: #2D3D1D;
        padding: 15px;
        border-radius: 10px;
        text-align: center;
    }
    .info-box {
        background-color: #1E3A5F;
        padding: 20px;
        border-radius: 10px;
        border-left: 5px solid #4DA6FF;
        color: #E8E8E8;
    }
    .info-box h3, .info-box h4 {
        color: #4DA6FF;
    }
    .warning-box {
        background-color: #4A3F2A;
        padding: 20px;
        border-radius: 10px;
        border-left: 5px solid #FFB74D;
        color: #E8E8E8;
    }
    .warning-box h4 {
        color: #FFB74D;
    }
    .success-box {
        background-color: #2A4A2A;
        padding: 20px;
        border-radius: 10px;
        border-left: 5px solid #81C784;
        color: #E8E8E8;
    }
    .eth-box {
        background-color: #3D3D1D;
        padding: 15px;
        border-radius: 10px;
        border: 2px solid #FFD700;
        margin: 10px 0;
    }
</style>
""",
    unsafe_allow_html=True,
)

# Titre principal
st.markdown(
    '<h1 class="main-title">🎲 Devine Nombre - DApp</h1>', unsafe_allow_html=True
)

# Initialisation de l'état de session
if "contract" not in st.session_state:
    st.session_state.contract = None
if "web3" not in st.session_state:
    st.session_state.web3 = None
if "connected" not in st.session_state:
    st.session_state.connected = False
if "history" not in st.session_state:
    st.session_state.history = []
if "version" not in st.session_state:
    st.session_state.version = "Version 1"
if "partie_id" not in st.session_state:
    st.session_state.partie_id = 0
if "computed_hash" not in st.session_state:
    st.session_state.computed_hash = ""

# Sidebar pour la configuration
with st.sidebar:
    st.header("⚙️ Configuration")

    # Sélection de la version du contrat
    version = st.selectbox(
        "Version du contrat",
        [
            "Version 1 - Base",
            "Version 2 - Récompenses ETH",
            "Version 3 - Multi-Parties",
            "Version 4 - Avancée Sécurisée",
        ],
        index=0,
    )
    st.session_state.version = version

    # Description de la version
    if "Version 1" in version:
        st.info("🎮 Jeu simple: devinez le nombre entre 1 et 100")
    elif "Version 2" in version:
        st.info("💰 Avec mises ETH: le gagnant remporte tout le pot!")
    elif "Version 3" in version:
        st.info("🎯 Multi-parties: plusieurs jeux simultanés sur un seul contrat")
    elif "Version 4" in version:
        st.info(
            "🔐 Confidentialité: nombre secret caché, A donne des indices, révélation en fin de partie"
        )

    st.divider()

    # Configuration du réseau
    st.subheader("🌐 Réseau Ethereum")

    network_options = {
        "Localhost (Ganache/Hardhat)": "http://127.0.0.1:8545",
        "Sepolia Testnet": "https://ethereum-sepolia-rpc.publicnode.com",
        "Personnalisé": "",
    }

    network_choice = st.selectbox("Réseau", list(network_options.keys()))

    if network_choice == "Personnalisé":
        rpc_url = st.text_input("URL RPC", placeholder="https://...")
    else:
        rpc_url = st.text_input("URL RPC", value=network_options[network_choice])

    st.divider()

    # Chargement de l'ABI
    st.subheader("📄 ABI du Contrat")

    abi_method = st.radio("Méthode de chargement", ["Fichier JSON", "Coller l'ABI"])

    abi = None
    if abi_method == "Fichier JSON":
        uploaded_file = st.file_uploader("Charger le fichier ABI (JSON)", type=["json"])
        if uploaded_file is not None:
            try:
                abi = json.load(uploaded_file)
                st.success("✅ ABI chargé!")
            except Exception as e:
                st.error(f"Erreur: {e}")
    else:
        abi_text = st.text_area("Coller l'ABI JSON ici", height=150)
        if abi_text:
            try:
                abi = json.loads(abi_text)
                st.success("✅ ABI valide!")
            except Exception as e:
                st.error(f"ABI invalide: {e}")

    st.divider()

    # Adresse du contrat
    st.subheader("📍 Adresse du Contrat")
    contract_address = st.text_input("Adresse du contrat déployé", placeholder="0x...")

    st.divider()

    # ID de la partie (Version 3 et 4)
    if "Version 3" in version or "Version 4" in version:
        st.subheader("🎯 ID de la Partie")
        st.session_state.partie_id = st.number_input(
            "ID de la partie à jouer", min_value=0, value=0, step=1
        )

    # Bouton de connexion
    if st.button("🔗 Connecter", type="primary", use_container_width=True):
        if rpc_url and abi and contract_address:
            try:
                web3 = Web3(Web3.HTTPProvider(rpc_url))

                if web3.is_connected():
                    contract_address_checksum = Web3.to_checksum_address(
                        contract_address
                    )
                    contract = web3.eth.contract(
                        address=contract_address_checksum, abi=abi
                    )

                    st.session_state.web3 = web3
                    st.session_state.contract = contract
                    st.session_state.connected = True
                    st.session_state.history = []

                    st.success("✅ Connecté!")
                    st.rerun()
                else:
                    st.error("❌ Connexion impossible")
            except Exception as e:
                st.error(f"❌ Erreur: {e}")
        else:
            st.error("⚠️ Remplissez tous les champs")

# Zone principale
if st.session_state.connected and st.session_state.contract:
    contract = st.session_state.contract
    web3 = st.session_state.web3
    version = st.session_state.version

    # Affichage de l'état de connexion
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Réseau", f"Chain ID: {web3.eth.chain_id}")
    with col2:
        st.metric("Block actuel", web3.eth.block_number)
    with col3:
        version_short = version.split(" - ")[0]
        st.metric("Version", version_short)

    st.divider()

    try:
        # Vérifier d'abord s'il y a des parties créées (pour V3/V4)
        nb_parties = 0
        try:
            nb_parties = contract.functions.nombreParties().call()
        except:
            nb_parties = (
                1  # V1/V2 n'ont pas nombreParties, on suppose qu'il y a une partie
            )

        if nb_parties == 0:
            st.warning("⚠️ Aucune partie n'existe encore sur ce contrat!")

            if "Version 3" in version or "Version 4" in version:
                st.subheader("🆕 Créer la première partie")

                if "Version 3" in version:
                    st.markdown(
                        "**Version 3** — Entrez directement le nombre secret que Joueur B devra deviner."
                    )

                    col_c1, col_c2, col_c3 = st.columns(3)
                    with col_c1:
                        c_nombre = st.number_input(
                            "Nombre secret (1-100)",
                            min_value=1,
                            max_value=100,
                            value=42,
                            step=1,
                            key="c3_nombre",
                        )
                    with col_c2:
                        c_joueur_b_addr = st.text_input(
                            "Adresse Joueur B", placeholder="0x...", key="c3_joueurb"
                        )
                    with col_c3:
                        c_essais = st.number_input(
                            "Essais max (1-50)",
                            min_value=1,
                            max_value=50,
                            value=7,
                            step=1,
                            key="c3_essais",
                        )

                    c_mise = st.number_input(
                        "Mise ETH (0 = sans mise)",
                        min_value=0.0,
                        value=0.0,
                        step=0.01,
                        format="%.4f",
                        key="c3_mise",
                    )
                    c_pk_createur = st.text_input(
                        "🔑 Clé privée Joueur A (créateur)",
                        type="password",
                        placeholder="0x...",
                        key="c3_pk",
                    )

                    if st.button(
                        "🆕 Créer la partie", type="primary", key="btn_creer3_init"
                    ):
                        if c_pk_createur and c_joueur_b_addr:
                            try:
                                pk_clean = normalize_hex(
                                    c_pk_createur, "Cle privee", expected_len=64
                                )
                                account_createur = Account.from_key(pk_clean)
                                joueur_b_cs = Web3.to_checksum_address(c_joueur_b_addr)
                                mise_wei = web3.to_wei(c_mise, "ether")
                                nonce = web3.eth.get_transaction_count(
                                    account_createur.address
                                )

                                tx = contract.functions.creerPartie(
                                    c_nombre, joueur_b_cs, c_essais
                                ).build_transaction(
                                    {
                                        "from": account_createur.address,
                                        "nonce": nonce,
                                        "gas": 300000,
                                        "gasPrice": web3.eth.gas_price,
                                        "value": mise_wei,
                                    }
                                )
                                signed_tx = web3.eth.account.sign_transaction(
                                    tx, pk_clean
                                )
                                tx_hash = web3.eth.send_raw_transaction(
                                    signed_tx.raw_transaction
                                )
                                with st.spinner("⏳ Création en cours..."):
                                    receipt = web3.eth.wait_for_transaction_receipt(
                                        tx_hash
                                    )
                                if receipt.status == 1:
                                    st.success("✅ Partie créée avec l'ID 0!")
                                    st.rerun()
                                else:
                                    st.error("❌ Transaction échouée!")
                            except ValueError as e:
                                st.error(f"❌ Erreur: {e}")
                            except Exception as e:
                                st.error(f"❌ Erreur: {e}")
                        else:
                            st.warning(
                                "⚠️ Remplissez l'adresse joueur B et la clé privée"
                            )

                elif "Version 4" in version:
                    st.markdown(
                        "**Version 4** — Votre nombre secret est caché via un hash. Calculez-le d'abord, puis créez la partie."
                    )

                    st.markdown(
                        "##### Étape 1 — Calculer le hash de votre nombre secret"
                    )
                    col_h1, col_h2 = st.columns(2)
                    with col_h1:
                        c4_nombre = st.number_input(
                            "Nombre secret (1-100)",
                            min_value=1,
                            max_value=100,
                            value=42,
                            step=1,
                            key="c4i_nombre",
                        )
                    with col_h2:
                        c4_sel = st.text_input(
                            "Sel (bytes32 hex)",
                            placeholder="0xaabbcc...ffff",
                            key="c4i_sel",
                        )

                    if st.button("🔢 Calculer le Hash", key="btn_calc_hash_init"):
                        if c4_sel:
                            try:
                                sel_hex = normalize_hex(c4_sel, "Sel", max_len=64)[2:]
                                sel_bytes = bytes.fromhex(sel_hex.zfill(64))
                                computed = contract.functions.calculerHash(
                                    c4_nombre, sel_bytes
                                ).call()
                                st.session_state.computed_hash = computed.hex()
                                st.success(f"Hash: 0x{computed.hex()}")
                            except ValueError as e:
                                st.error(f"❌ Erreur: {e}")
                            except Exception as e:
                                st.error(f"❌ Erreur: {e}")
                        else:
                            st.warning("⚠️ Entrez un sel")

                    if st.session_state.computed_hash:
                        st.info(f"Hash calculé: `0x{st.session_state.computed_hash}`")

                    st.markdown("##### Étape 2 — Créer la partie")
                    c4_hash_val = st.text_input(
                        "Hash (bytes32)",
                        value=(
                            f"0x{st.session_state.computed_hash}"
                            if st.session_state.computed_hash
                            else ""
                        ),
                        placeholder="0x...",
                        key="c4i_hash",
                    )
                    col_c1, col_c2, col_c3 = st.columns(3)
                    with col_c1:
                        c4_joueur_b = st.text_input(
                            "Adresse Joueur B", placeholder="0x...", key="c4i_joueurb"
                        )
                    with col_c2:
                        c4_essais = st.number_input(
                            "Essais max (1-50)",
                            min_value=1,
                            max_value=50,
                            value=7,
                            step=1,
                            key="c4i_essais",
                        )
                    with col_c3:
                        c4_mise = st.number_input(
                            "Mise ETH (0 = sans mise)",
                            min_value=0.0,
                            value=0.0,
                            step=0.01,
                            format="%.4f",
                            key="c4i_mise",
                        )

                    c4_pk_createur = st.text_input(
                        "🔑 Clé privée Joueur A (créateur)",
                        type="password",
                        placeholder="0x...",
                        key="c4i_pk",
                    )

                    if st.button(
                        "🆕 Créer la partie", type="primary", key="btn_creer4_init"
                    ):
                        if c4_pk_createur and c4_joueur_b and c4_hash_val:
                            try:
                                pk_clean = normalize_hex(
                                    c4_pk_createur, "Cle privee", expected_len=64
                                )
                                account_createur = Account.from_key(pk_clean)
                                joueur_b_cs = Web3.to_checksum_address(c4_joueur_b)
                                hash_hex = normalize_hex(
                                    c4_hash_val, "Hash", expected_len=64
                                )[2:]
                                hash_bytes = bytes.fromhex(hash_hex)
                                mise_wei = web3.to_wei(c4_mise, "ether")
                                nonce = web3.eth.get_transaction_count(
                                    account_createur.address
                                )

                                tx = contract.functions.creerPartie(
                                    hash_bytes, joueur_b_cs, c4_essais
                                ).build_transaction(
                                    {
                                        "from": account_createur.address,
                                        "nonce": nonce,
                                        "gas": 300000,
                                        "gasPrice": web3.eth.gas_price,
                                        "value": mise_wei,
                                    }
                                )
                                signed_tx = web3.eth.account.sign_transaction(
                                    tx, pk_clean
                                )
                                tx_hash = web3.eth.send_raw_transaction(
                                    signed_tx.raw_transaction
                                )
                                with st.spinner("⏳ Création en cours..."):
                                    receipt = web3.eth.wait_for_transaction_receipt(
                                        tx_hash
                                    )
                                if receipt.status == 1:
                                    st.success("✅ Partie créée avec l'ID 0!")
                                    st.rerun()
                                else:
                                    st.error("❌ Transaction échouée!")
                            except ValueError as e:
                                st.error(f"❌ Erreur: {e}")
                            except Exception as e:
                                st.error(f"❌ Erreur: {e}")
                        else:
                            st.warning(
                                "⚠️ Remplissez le hash, l'adresse joueur B et la clé privée"
                            )
            else:
                st.info(
                    "Pour V1/V2, la partie est configurée au déploiement du contrat."
                )

            st.stop()

        # Variables communes
        joueur_a = contract.functions.joueurA().call()
        joueur_b = contract.functions.joueurB().call()
        essais_max = contract.functions.essaisMax().call()
        essais_utilises = contract.functions.essaisUtilises().call()
        termine = contract.functions.termine().call()

        # Variables spécifiques Version 2 et 3
        mise_a = 0
        mise_b = 0
        pot = 0
        joueur_b_a_rejoint = True

        if "Version 2" in version:
            try:
                mise_a = contract.functions.miseA().call()
                mise_b = contract.functions.miseB().call()
                pot = contract.functions.pot().call()
                joueur_b_a_rejoint = contract.functions.joueurBARejoint().call()
            except:
                pass

        # Variable spécifique V4 - Tour par tour
        attente_reponse = False
        proposition_en_attente = 0

        if "Version 3" in version:
            try:
                partie_id = st.session_state.partie_id
                # Utiliser les nouvelles fonctions séparées
                partie_base = contract.functions.getPartieBase(partie_id).call()
                joueur_a = partie_base[0]
                joueur_b = partie_base[1]
                essais_max = partie_base[2]
                essais_utilises = partie_base[3]
                termine = partie_base[4]
                joueur_b_a_rejoint = partie_base[5]

                partie_mises = contract.functions.getPartieMises(partie_id).call()
                mise_a = partie_mises[0]
                mise_b = partie_mises[1]
                pot = partie_mises[2]
            except Exception as e:
                st.warning(f"Partie {partie_id} non trouvée ou erreur: {e}")

        # V4 spécifique
        attente_revele = False

        if "Version 4" in version:
            try:
                partie_id = st.session_state.partie_id
                # V4 utilise des mappings publics directement
                joueur_a = contract.functions.joueurAPartie(partie_id).call()
                joueur_b = contract.functions.joueurBPartie(partie_id).call()
                essais_max = contract.functions.essaisMaxPartie(partie_id).call()
                essais_utilises = contract.functions.essaisUtilisesPartie(
                    partie_id
                ).call()
                termine = contract.functions.terminePartie(partie_id).call()
                joueur_b_a_rejoint = contract.functions.joueurBRejoindre(
                    partie_id
                ).call()
                mise_a = contract.functions.miseAPartie(partie_id).call()
                mise_b = contract.functions.miseBPartie(partie_id).call()
                pot = contract.functions.potPartie(partie_id).call()
                # V4 Tour par tour
                attente_reponse = contract.functions.attenteReponse(partie_id).call()
                proposition_en_attente = contract.functions.propositionEnAttente(
                    partie_id
                ).call()
                attente_revele = contract.functions.attenteRevele(partie_id).call()
            except Exception as e:
                st.warning(f"Partie {partie_id} non trouvée ou erreur: {e}")

        # Affichage des informations du jeu
        st.subheader("📊 État du Jeu")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**👤 Joueurs**")
            st.code(f"Joueur A: {joueur_a}")
            st.code(f"Joueur B: {joueur_b}")

            # Afficher les mises pour V2/V3/V4
            if (
                "Version 2" in version
                or "Version 3" in version
                or "Version 4" in version
            ):
                if mise_a > 0:
                    st.markdown("**💰 Mises**")
                    mise_a_eth = web3.from_wei(mise_a, "ether")
                    mise_b_eth = web3.from_wei(mise_b, "ether")
                    pot_eth = web3.from_wei(pot, "ether")

                    st.markdown(
                        f"""
                    <div class="eth-box">
                        <p>🅰️ Mise A: <strong>{mise_a_eth} ETH</strong></p>
                        <p>🅱️ Mise B: <strong>{mise_b_eth} ETH</strong></p>
                        <p>🏆 Pot Total: <strong>{pot_eth} ETH</strong></p>
                    </div>
                    """,
                        unsafe_allow_html=True,
                    )

        with col2:
            progress = essais_utilises / essais_max if essais_max > 0 else 0
            st.write(f"**🎯 Essais:** {essais_utilises} / {essais_max}")
            st.progress(progress)

            status = "🔴 Terminée" if termine else "🟢 En cours"
            st.write(f"**📌 Statut:** {status}")

            # Statut de rejoindre pour V2/V3/V4
            if (
                "Version 2" in version
                or "Version 3" in version
                or "Version 4" in version
            ) and mise_a > 0:
                if joueur_b_a_rejoint:
                    st.success("✅ Joueur B a rejoint la partie")
                else:
                    st.warning("⏳ En attente que B rejoigne avec sa mise")

            # Statut tour par tour pour V4
            if "Version 4" in version:
                if attente_revele:
                    st.error("🔓 Jeu terminé logiquement - A doit révéler son secret")
                elif attente_reponse:
                    st.warning(
                        f"⏳ Proposition {proposition_en_attente} en attente - A doit donner un indice"
                    )
                else:
                    st.success("🎮 B peut proposer un nombre")

            if termine:
                try:
                    if "Version 4" in version:
                        gagnant_addr = contract.functions.gagnantPartie(
                            st.session_state.partie_id
                        ).call()
                        raison_fin = contract.functions.raisonFinPartie(
                            st.session_state.partie_id
                        ).call()
                    elif "Version 3" in version:
                        gagnant_addr = contract.functions.gagnantPartie(
                            st.session_state.partie_id
                        ).call()
                        raison_fin = contract.functions.raisonFinPartie(
                            st.session_state.partie_id
                        ).call()
                    else:
                        gagnant_addr = contract.functions.gagnant().call()
                        raison_fin = contract.functions.raisonFin().call()
                    st.success(f"🏆 Gagnant: {gagnant_addr[:10]}...")
                    st.info(f"📝 Raison: {raison_fin}")
                except:
                    pass

        # Dernière réponse
        try:
            if "Version 3" in version or "Version 4" in version:
                derniere_reponse = contract.functions.derniereReponseTextePartie(
                    st.session_state.partie_id
                ).call()
            else:
                derniere_reponse = contract.functions.derniereReponseTexte().call()

            if derniere_reponse != "AUCUNE":
                st.subheader("📢 Dernière Réponse")
                if derniere_reponse == "PLUS_GRAND":
                    st.markdown(
                        '<p class="response-plus-grand">⬆️ PLUS GRAND - Le nombre secret est plus grand!</p>',
                        unsafe_allow_html=True,
                    )
                elif derniere_reponse == "PLUS_PETIT":
                    st.markdown(
                        '<p class="response-plus-petit">⬇️ PLUS PETIT - Le nombre secret est plus petit!</p>',
                        unsafe_allow_html=True,
                    )
                elif derniere_reponse == "CORRECT":
                    st.markdown(
                        '<p class="response-correct">🎉 CORRECT - Bravo, vous avez trouvé!</p>',
                        unsafe_allow_html=True,
                    )
        except:
            pass

        st.divider()

        # Créer une nouvelle partie (Joueur A) - Version 3 et 4
        if "Version 3" in version or "Version 4" in version:
            with st.expander("🆕 Créer une nouvelle partie (Joueur A)"):

                if "Version 3" in version:
                    st.markdown(
                        "**Version 3** — Entrez le nombre secret que Joueur B devra deviner."
                    )

                    col_ec1, col_ec2, col_ec3 = st.columns(3)
                    with col_ec1:
                        ec3_nombre = st.number_input(
                            "Nombre secret (1-100)",
                            min_value=1,
                            max_value=100,
                            value=42,
                            step=1,
                            key="ec3_nombre",
                        )
                    with col_ec2:
                        ec3_joueur_b = st.text_input(
                            "Adresse Joueur B", placeholder="0x...", key="ec3_joueurb"
                        )
                    with col_ec3:
                        ec3_essais = st.number_input(
                            "Essais max (1-50)",
                            min_value=1,
                            max_value=50,
                            value=7,
                            step=1,
                            key="ec3_essais",
                        )

                    ec3_mise = st.number_input(
                        "Mise ETH (0 = sans mise)",
                        min_value=0.0,
                        value=0.0,
                        step=0.01,
                        format="%.4f",
                        key="ec3_mise",
                    )
                    ec3_pk = st.text_input(
                        "🔑 Clé privée Joueur A",
                        type="password",
                        placeholder="0x...",
                        key="ec3_pk",
                    )

                    if st.button(
                        "🆕 Créer la partie", type="primary", key="btn_ec3_creer"
                    ):
                        if ec3_pk and ec3_joueur_b:
                            try:
                                pk_clean = normalize_hex(
                                    ec3_pk, "Cle privee", expected_len=64
                                )
                                account_a = Account.from_key(pk_clean)
                                joueur_b_cs = Web3.to_checksum_address(ec3_joueur_b)
                                mise_wei = web3.to_wei(ec3_mise, "ether")
                                nonce = web3.eth.get_transaction_count(
                                    account_a.address
                                )

                                tx = contract.functions.creerPartie(
                                    ec3_nombre, joueur_b_cs, ec3_essais
                                ).build_transaction(
                                    {
                                        "from": account_a.address,
                                        "nonce": nonce,
                                        "gas": 300000,
                                        "gasPrice": web3.eth.gas_price,
                                        "value": mise_wei,
                                    }
                                )
                                signed_tx = web3.eth.account.sign_transaction(
                                    tx, pk_clean
                                )
                                tx_hash = web3.eth.send_raw_transaction(
                                    signed_tx.raw_transaction
                                )
                                with st.spinner("⏳ Création en cours..."):
                                    receipt = web3.eth.wait_for_transaction_receipt(
                                        tx_hash
                                    )
                                if receipt.status == 1:
                                    st.success(
                                        f"✅ Partie créée avec l'ID {nb_parties}!"
                                    )
                                    st.rerun()
                                else:
                                    st.error("❌ Transaction échouée!")
                            except ValueError as e:
                                st.error(f"❌ Erreur: {e}")
                            except Exception as e:
                                st.error(f"❌ Erreur: {e}")
                        else:
                            st.warning(
                                "⚠️ Remplissez l'adresse joueur B et la clé privée"
                            )

                elif "Version 4" in version:
                    st.markdown(
                        "**Version 4** — Votre nombre est caché, calculez le hash d'abord."
                    )

                    st.markdown("##### Étape 1 — Calculer le hash")
                    col_eh1, col_eh2 = st.columns(2)
                    with col_eh1:
                        ec4_nombre = st.number_input(
                            "Nombre secret (1-100)",
                            min_value=1,
                            max_value=100,
                            value=42,
                            step=1,
                            key="ec4_nombre",
                        )
                    with col_eh2:
                        ec4_sel = st.text_input(
                            "Sel (bytes32 hex)",
                            placeholder="0xaabbcc...ffff",
                            key="ec4_sel",
                        )

                    if st.button("🔢 Calculer le Hash", key="btn_ec4_hash"):
                        if ec4_sel:
                            try:
                                sel_hex = normalize_hex(ec4_sel, "Sel", max_len=64)[2:]
                                sel_bytes = bytes.fromhex(sel_hex.zfill(64))
                                computed = contract.functions.calculerHash(
                                    ec4_nombre, sel_bytes
                                ).call()
                                st.session_state.computed_hash = computed.hex()
                                st.success(f"Hash: 0x{computed.hex()}")
                            except ValueError as e:
                                st.error(f"❌ Erreur: {e}")
                            except Exception as e:
                                st.error(f"❌ Erreur: {e}")
                        else:
                            st.warning("⚠️ Entrez un sel")

                    if st.session_state.computed_hash:
                        st.info(f"Hash calculé: `0x{st.session_state.computed_hash}`")

                    st.markdown("##### Étape 2 — Créer la partie")
                    ec4_hash = st.text_input(
                        "Hash (bytes32)",
                        value=(
                            f"0x{st.session_state.computed_hash}"
                            if st.session_state.computed_hash
                            else ""
                        ),
                        placeholder="0x...",
                        key="ec4_hash",
                    )
                    col_ec1, col_ec2, col_ec3 = st.columns(3)
                    with col_ec1:
                        ec4_joueur_b = st.text_input(
                            "Adresse Joueur B", placeholder="0x...", key="ec4_joueurb"
                        )
                    with col_ec2:
                        ec4_essais = st.number_input(
                            "Essais max (1-50)",
                            min_value=1,
                            max_value=50,
                            value=7,
                            step=1,
                            key="ec4_essais",
                        )
                    with col_ec3:
                        ec4_mise = st.number_input(
                            "Mise ETH (0 = sans mise)",
                            min_value=0.0,
                            value=0.0,
                            step=0.01,
                            format="%.4f",
                            key="ec4_mise",
                        )

                    ec4_pk = st.text_input(
                        "🔑 Clé privée Joueur A",
                        type="password",
                        placeholder="0x...",
                        key="ec4_pk",
                    )

                    if st.button(
                        "🆕 Créer la partie", type="primary", key="btn_ec4_creer"
                    ):
                        if ec4_pk and ec4_joueur_b and ec4_hash:
                            try:
                                pk_clean = normalize_hex(
                                    ec4_pk, "Cle privee", expected_len=64
                                )
                                account_a = Account.from_key(pk_clean)
                                joueur_b_cs = Web3.to_checksum_address(ec4_joueur_b)
                                hash_hex = normalize_hex(
                                    ec4_hash, "Hash", expected_len=64
                                )[2:]
                                hash_bytes = bytes.fromhex(hash_hex)
                                mise_wei = web3.to_wei(ec4_mise, "ether")
                                nonce = web3.eth.get_transaction_count(
                                    account_a.address
                                )

                                tx = contract.functions.creerPartie(
                                    hash_bytes, joueur_b_cs, ec4_essais
                                ).build_transaction(
                                    {
                                        "from": account_a.address,
                                        "nonce": nonce,
                                        "gas": 300000,
                                        "gasPrice": web3.eth.gas_price,
                                        "value": mise_wei,
                                    }
                                )
                                signed_tx = web3.eth.account.sign_transaction(
                                    tx, pk_clean
                                )
                                tx_hash = web3.eth.send_raw_transaction(
                                    signed_tx.raw_transaction
                                )
                                with st.spinner("⏳ Création en cours..."):
                                    receipt = web3.eth.wait_for_transaction_receipt(
                                        tx_hash
                                    )
                                if receipt.status == 1:
                                    st.success(
                                        f"✅ Partie créée avec l'ID {nb_parties}!"
                                    )
                                    st.rerun()
                                else:
                                    st.error("❌ Transaction échouée!")
                            except ValueError as e:
                                st.error(f"❌ Erreur: {e}")
                            except Exception as e:
                                st.error(f"❌ Erreur: {e}")
                        else:
                            st.warning(
                                "⚠️ Remplissez le hash, l'adresse joueur B et la clé privée"
                            )

        # Zone de jeu
        if not termine:
            # ═══════════════════════════════════════════════════════════════
            # SECTION JOUEUR A - Donner un indice (V4 Tour par Tour)
            # Le nombre secret n'est JAMAIS révélé ici, seulement un indice
            # ═══════════════════════════════════════════════════════════════
            if "Version 4" in version and attente_reponse and not attente_revele:
                st.subheader("🅰️ Joueur A - Donner un Indice")
                st.warning(f"📨 Joueur B a proposé : **{proposition_en_attente}**")
                st.info(
                    "🔐 Choisissez l'indice à donner à B. Votre nombre reste secret ! L'honnêteté sera vérifiée à la fin."
                )

                reponse_choix = st.selectbox(
                    "Votre indice",
                    ["PLUS_GRAND", "PLUS_PETIT", "CORRECT"],
                    index=0,
                    key="reponse_choix",
                )
                # Convertir en valeur enum: PLUS_PETIT=1, PLUS_GRAND=2, CORRECT=3
                reponse_map = {"PLUS_PETIT": 1, "PLUS_GRAND": 2, "CORRECT": 3}
                reponse_val = reponse_map[reponse_choix]

                private_key_a = st.text_input(
                    "🔑 Clé privée Joueur A",
                    type="password",
                    placeholder="0x...",
                    key="pk_a",
                )

                if st.button("📤 Envoyer l'indice", type="primary", key="btn_repondre"):
                    if private_key_a:
                        try:
                            pk_clean = normalize_hex(
                                private_key_a, "Cle privee", expected_len=64
                            )
                            account_a = Account.from_key(pk_clean)

                            if account_a.address.lower() != joueur_a.lower():
                                st.error(
                                    f"⚠️ Votre adresse ne correspond pas au joueur A"
                                )
                            else:
                                nonce = web3.eth.get_transaction_count(
                                    account_a.address
                                )
                                partie_id = st.session_state.partie_id

                                tx = contract.functions.repondre(
                                    partie_id, reponse_val
                                ).build_transaction(
                                    {
                                        "from": account_a.address,
                                        "nonce": nonce,
                                        "gas": 200000,
                                        "gasPrice": web3.eth.gas_price,
                                    }
                                )

                                signed_tx = web3.eth.account.sign_transaction(
                                    tx, pk_clean
                                )
                                tx_hash = web3.eth.send_raw_transaction(
                                    signed_tx.raw_transaction
                                )

                                with st.spinner("⏳ Transaction en cours..."):
                                    receipt = web3.eth.wait_for_transaction_receipt(
                                        tx_hash
                                    )

                                if receipt.status == 1:
                                    st.success("✅ Indice envoyé!")
                                    st.rerun()
                                else:
                                    st.error("❌ Transaction échouée!")
                        except ValueError as e:
                            st.error(f"❌ Erreur: {e}")
                        except Exception as e:
                            st.error(f"❌ Erreur: {e}")
                    else:
                        st.warning("⚠️ Entrez votre clé privée")

                st.divider()

            # ═══════════════════════════════════════════════════════════════
            # SECTION JOUEUR A - Révéler le secret (fin de partie V4)
            # A doit prouver son honnêteté en révélant nombre + sel
            # ═══════════════════════════════════════════════════════════════
            if "Version 4" in version and attente_revele:
                st.subheader("🔓 Joueur A - Révéler le Secret")
                st.error(
                    "⚠️ Le jeu est terminé logiquement. Vous devez maintenant révéler votre nombre secret et votre sel pour prouver votre honnêteté."
                )
                st.info(
                    "Le contrat vérifiera le hash ET que tous vos indices étaient corrects. Si vous avez triché, B gagne automatiquement !"
                )

                col_r1, col_r2 = st.columns(2)
                with col_r1:
                    nombre_revele = st.number_input(
                        "Votre nombre secret (1-100)",
                        min_value=1,
                        max_value=100,
                        value=50,
                        step=1,
                        key="nombre_revele",
                    )
                with col_r2:
                    sel_revele = st.text_input(
                        "Votre sel (bytes32)", placeholder="0x1234...", key="sel_revele"
                    )

                private_key_a_rev = st.text_input(
                    "🔑 Clé privée Joueur A",
                    type="password",
                    placeholder="0x...",
                    key="pk_a_rev",
                )

                if st.button("🔓 Révéler le Secret", type="primary", key="btn_reveler"):
                    if private_key_a_rev and sel_revele:
                        try:
                            pk_clean = normalize_hex(
                                private_key_a_rev, "Cle privee", expected_len=64
                            )
                            account_a = Account.from_key(pk_clean)

                            if account_a.address.lower() != joueur_a.lower():
                                st.error(
                                    f"⚠️ Votre adresse ne correspond pas au joueur A"
                                )
                            else:
                                sel_hex = normalize_hex(sel_revele, "Sel", max_len=64)[
                                    2:
                                ]
                                sel_bytes = bytes.fromhex(sel_hex.zfill(64))

                                nonce = web3.eth.get_transaction_count(
                                    account_a.address
                                )
                                partie_id = st.session_state.partie_id

                                tx = contract.functions.revelerSecret(
                                    partie_id, nombre_revele, sel_bytes
                                ).build_transaction(
                                    {
                                        "from": account_a.address,
                                        "nonce": nonce,
                                        "gas": 300000,
                                        "gasPrice": web3.eth.gas_price,
                                    }
                                )

                                signed_tx = web3.eth.account.sign_transaction(
                                    tx, pk_clean
                                )
                                tx_hash = web3.eth.send_raw_transaction(
                                    signed_tx.raw_transaction
                                )

                                with st.spinner("⏳ Vérification en cours..."):
                                    receipt = web3.eth.wait_for_transaction_receipt(
                                        tx_hash
                                    )

                                if receipt.status == 1:
                                    st.success("✅ Secret révélé et vérifié!")
                                    st.rerun()
                                else:
                                    st.error("❌ Transaction échouée - hash incorrect!")
                        except ValueError as e:
                            st.error(f"❌ Erreur: {e}")
                        except Exception as e:
                            st.error(f"❌ Erreur: {e}")
                    else:
                        st.warning("⚠️ Remplissez la clé privée et le sel")

                st.divider()

            # Bouton Rejoindre pour V2/V3/V4 (si B n'a pas encore rejoint)
            if (
                (
                    "Version 2" in version
                    or "Version 3" in version
                    or "Version 4" in version
                )
                and mise_a > 0
                and not joueur_b_a_rejoint
            ):
                st.subheader("🤝 Rejoindre la Partie")

                mise_requise = web3.from_wei(mise_a, "ether")
                st.info(f"💰 Mise requise: {mise_requise} ETH")

                pk_rejoin = st.text_input(
                    "🔑 Clé privée Joueur B", type="password", placeholder="0x...", key="pk_b_rejoin"
                )

                if st.button("💰 Rejoindre avec mise", type="primary"):
                    if pk_rejoin:
                        try:
                            pk_clean = normalize_hex(
                                pk_rejoin, "Cle privee", expected_len=64
                            )
                            account = Account.from_key(pk_clean)

                            if account.address.lower() != joueur_b.lower():
                                st.error(
                                    f"⚠️ Votre adresse ne correspond pas au joueur B"
                                )
                            else:
                                nonce = web3.eth.get_transaction_count(account.address)

                                if "Version 3" in version or "Version 4" in version:
                                    tx = contract.functions.rejoindre(
                                        st.session_state.partie_id
                                    ).build_transaction(
                                        {
                                            "from": account.address,
                                            "nonce": nonce,
                                            "gas": 150000,
                                            "gasPrice": web3.eth.gas_price,
                                            "value": mise_a,
                                        }
                                    )
                                else:
                                    tx = contract.functions.rejoindre().build_transaction(
                                        {
                                            "from": account.address,
                                            "nonce": nonce,
                                            "gas": 150000,
                                            "gasPrice": web3.eth.gas_price,
                                            "value": mise_a,
                                        }
                                    )

                                signed_tx = web3.eth.account.sign_transaction(
                                    tx, pk_clean
                                )
                                tx_hash = web3.eth.send_raw_transaction(
                                    signed_tx.raw_transaction
                                )

                                with st.spinner("⏳ Transaction en cours..."):
                                    receipt = web3.eth.wait_for_transaction_receipt(
                                        tx_hash
                                    )

                                if receipt.status == 1:
                                    st.success("✅ Vous avez rejoint la partie!")
                                    st.rerun()
                                else:
                                    st.error("❌ Transaction échouée!")
                        except ValueError as e:
                            st.error(f"❌ Erreur: {e}")
                        except Exception as e:
                            st.error(f"❌ Erreur: {e}")
                    else:
                        st.warning("⚠️ Entrez votre clé privée")

            # Formulaire de proposition
            peut_jouer = joueur_b_a_rejoint or mise_a == 0
            if "Version 4" in version:
                # V4 Tour par tour: B peut jouer seulement si pas en attente de réponse/révélation de A
                peut_jouer = peut_jouer and not attente_reponse and not attente_revele
            if peut_jouer:
                st.subheader("🎮 Faire une Proposition")

                col1, col2, col3 = st.columns([2, 1, 1])

                with col1:
                    proposition = st.number_input(
                        "Votre proposition (1-100)",
                        min_value=1,
                        max_value=100,
                        value=50,
                        step=1,
                    )

                with col2:
                    st.write("")
                    st.write("")
                    proposer_btn = st.button(
                        "🚀 Proposer", type="primary", use_container_width=True
                    )

                with col3:
                    st.write("")
                    st.write("")
                    refresh_btn = st.button("🔄 Rafraîchir", use_container_width=True)

                pk_proposer = st.text_input(
                    "🔑 Clé privée Joueur B", type="password", placeholder="0x...", key="pk_b_proposer"
                )

                if proposer_btn:
                    if pk_proposer:
                        try:
                            pk_clean = normalize_hex(
                                pk_proposer, "Cle privee", expected_len=64
                            )
                            account = Account.from_key(pk_clean)

                            if account.address.lower() != joueur_b.lower():
                                st.error(
                                    f"⚠️ Votre adresse ({account.address}) ne correspond pas au joueur B ({joueur_b})"
                                )
                            else:
                                nonce = web3.eth.get_transaction_count(account.address)

                                # Version 3 et 4 utilisent proposer(partieId, nombre)
                                if "Version 3" in version or "Version 4" in version:
                                    partie_id = st.session_state.partie_id
                                    gas_estimate = contract.functions.proposer(
                                        partie_id, proposition
                                    ).estimate_gas({"from": account.address})
                                    tx = contract.functions.proposer(
                                        partie_id, proposition
                                    ).build_transaction(
                                        {
                                            "from": account.address,
                                            "nonce": nonce,
                                            "gas": gas_estimate + 20000,
                                            "gasPrice": web3.eth.gas_price,
                                        }
                                    )
                                else:
                                    gas_estimate = contract.functions.proposer(
                                        proposition
                                    ).estimate_gas({"from": account.address})
                                    tx = contract.functions.proposer(
                                        proposition
                                    ).build_transaction(
                                        {
                                            "from": account.address,
                                            "nonce": nonce,
                                            "gas": gas_estimate + 20000,
                                            "gasPrice": web3.eth.gas_price,
                                        }
                                    )

                                signed_tx = web3.eth.account.sign_transaction(
                                    tx, pk_clean
                                )
                                tx_hash = web3.eth.send_raw_transaction(
                                    signed_tx.raw_transaction
                                )

                                with st.spinner("⏳ Transaction en cours..."):
                                    receipt = web3.eth.wait_for_transaction_receipt(
                                        tx_hash
                                    )

                                if receipt.status == 1:
                                    st.success(f"✅ Transaction réussie!")
                                    st.session_state.history.append(
                                        {
                                            "proposition": proposition,
                                            "tx_hash": tx_hash.hex(),
                                        }
                                    )
                                    st.rerun()
                                else:
                                    st.error("❌ Transaction échouée!")
                        except ValueError as e:
                            st.error(f"❌ Erreur: {e}")
                        except Exception as e:
                            st.error(f"❌ Erreur: {e}")
                    else:
                        st.warning("⚠️ Entrez votre clé privée")

                if refresh_btn:
                    st.rerun()

        else:
            st.markdown('<div class="success-box">', unsafe_allow_html=True)
            st.subheader("🏁 Partie Terminée!")
            try:
                if "Version 4" in version or "Version 3" in version:
                    gagnant_fin = contract.functions.gagnantPartie(
                        st.session_state.partie_id
                    ).call()
                    raison_fin = contract.functions.raisonFinPartie(
                        st.session_state.partie_id
                    ).call()
                else:
                    gagnant_fin = contract.functions.gagnant().call()
                    raison_fin = contract.functions.raisonFin().call()

                if gagnant_fin.lower() == joueur_b.lower():
                    st.balloons()
                    st.success(f"🎉 Le Joueur B a gagné! {raison_fin}")
                else:
                    st.info(f"😔 Le Joueur A a gagné. {raison_fin}")
            except:
                st.info("La partie est terminée.")
            st.markdown("</div>", unsafe_allow_html=True)

        # Historique
        if st.session_state.history:
            st.divider()
            st.subheader("📜 Historique de la session")
            for i, h in enumerate(st.session_state.history, 1):
                st.write(
                    f"{i}. Proposition: **{h['proposition']}** - Tx: `{h['tx_hash'][:20]}...`"
                )

    except Exception as e:
        st.error(f"❌ Erreur: {e}")
        st.info("Vérifiez l'ABI et l'adresse du contrat.")

else:
    # Écran d'accueil
    st.markdown(
        """
    <div class="info-box">
    <h3>🎮 Bienvenue dans Devine Nombre!</h3>
    <p>Cette DApp vous permet d'interagir avec les smart contracts Devine Nombre déployés sur Ethereum.</p>
    
    <h4>📋 Comment jouer:</h4>
    <ol>
        <li><strong>Déployez</strong> le contrat (V1, V2, V3 ou V4) sur Remix avec MetaMask</li>
        <li><strong>Copiez</strong> l'ABI depuis Remix (Compilation > ABI)</li>
        <li><strong>Copiez</strong> l'adresse du contrat déployé</li>
        <li><strong>Configurez</strong> la connexion dans la barre latérale</li>
        <li><strong>Jouez</strong> en proposant des nombres!</li>
    </ol>
    </div>
    """,
        unsafe_allow_html=True,
    )

    st.divider()

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.subheader("🎮 Version 1")
        st.markdown(
            """
        **Jeu de Base**
        - Devinez un nombre (1-100)
        - Essais limités
        - PLUS GRAND / PLUS PETIT / CORRECT
        - Sans mise ETH
        """
        )

    with col2:
        st.subheader("💰 Version 2")
        st.markdown(
            """
        **Avec Récompenses**
        - Même règles que V1
        - Joueur A mise en ETH
        - Joueur B doit miser pareil
        - Le gagnant remporte tout!
        """
        )

    with col3:
        st.subheader("🎯 Version 3")
        st.markdown(
            """
        **Multi-Parties**
        - Un seul contrat déployé
        - Plusieurs parties simultanées
        - Avec ou sans mises
        - Système d'IDs de parties
        """
        )

    with col4:
        st.subheader("🔐 Version 4")
        st.markdown(
            """
        **Confidentialité du nombre**
        - Hash commit-reveal
        - Nombre secret JAMAIS révélé pendant le jeu
        - A donne des indices (PLUS GRAND/PETIT)
        - Révélation en fin de partie
        - Anti-triche vérifié par le contrat
        """
        )

    st.divider()

    st.markdown(
        """
    <div class="warning-box">
    <h4>⚠️ Sécurité</h4>
    <ul>
        <li>N'utilisez <strong>jamais</strong> une clé privée avec de vrais fonds!</li>
        <li>Utilisez un réseau de test (Sepolia) ou local (Ganache)</li>
        <li>La clé privée reste locale et n'est jamais transmise</li>
    </ul>
    </div>
    """,
        unsafe_allow_html=True,
    )

# Footer
st.divider()
st.markdown(
    """
<div style="text-align: center; color: #888; font-size: 0.9em;">
    <p>🎲 Devine Nombre DApp - M2 ISD Blockchain</p>
    <p>Streamlit + Web3.py | Versions 1, 2, 3 & 4</p>
</div>
""",
    unsafe_allow_html=True,
)
