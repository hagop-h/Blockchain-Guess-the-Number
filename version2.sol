// SPDX-License-Identifier: GPL-3.0
pragma solidity ^0.8.20;

/*
    ╔═══════════════════════════════════════════════════════════════╗
    ║                    DEVINE NOMBRE - VERSION 2                  ║
    ║                    Jeu avec Récompenses ETH                   ║
    ╠═══════════════════════════════════════════════════════════════╣
    ║  Règles:                                                      ║
    ║  - Joueur A déploie le contrat avec une mise en ETH           ║
    ║  - Joueur B rejoint en misant le même montant                 ║
    ║  - Si B trouve le nombre → B gagne tout le pot                ║
    ║  - Si B épuise ses essais → A gagne tout le pot               ║
    ╚═══════════════════════════════════════════════════════════════╝
*/

contract DevineNombreV2 {

    // ═══════════════════════════════════════════════════════════════
    // VARIABLES D'ÉTAT
    // ═══════════════════════════════════════════════════════════════

    address payable public joueurA;    // Créateur de la partie
    address payable public joueurB;    // Joueur qui devine
    uint8 private nombreSecret;        // Nombre à deviner (1-100)
    uint8 public essaisMax;            // Nombre maximum d'essais
    uint8 public essaisUtilises;       // Compteur d'essais
    bool public termine;               // État de la partie
    
    // Mises et pot
    uint256 public miseA;              // Mise du joueur A
    uint256 public miseB;              // Mise du joueur B
    uint256 public pot;                // Total des mises
    bool public joueurBARejoint;       // B a-t-il rejoint la partie ?
    
    // Résultat de la partie
    address public gagnant;
    string public raisonFin;
    uint256 public gainGagnant;        // Montant gagné

    // ═══════════════════════════════════════════════════════════════
    // ÉNUMÉRATIONS
    // ═══════════════════════════════════════════════════════════════

    enum Reponse { PLUS_PETIT, PLUS_GRAND, CORRECT }
    Reponse public derniereReponse;

    // ═══════════════════════════════════════════════════════════════
    // ÉVÉNEMENTS
    // ═══════════════════════════════════════════════════════════════

    event PartieCreee(
        address indexed joueurA, 
        address indexed joueurB, 
        uint8 essaisMax,
        uint256 miseA
    );
    
    event JoueurBARejoint(
        address indexed joueurB,
        uint256 miseB,
        uint256 potTotal
    );
    
    event Proposition(
        address indexed joueur, 
        uint8 nombre, 
        Reponse reponse, 
        uint8 essaisRestants
    );
    
    event PartieTerminee(
        address indexed gagnant, 
        string raison,
        uint256 gain
    );

    // ═══════════════════════════════════════════════════════════════
    // MODIFICATEURS
    // ═══════════════════════════════════════════════════════════════

    modifier seulementB() {
        require(msg.sender == joueurB, "Seul le joueur B peut jouer");
        _;
    }

    modifier partieEnCours() {
        require(!termine, "La partie est terminee");
        _;
    }

    modifier joueurBDoitRejoindre() {
        require(joueurBARejoint, "Le joueur B doit d'abord rejoindre avec sa mise");
        _;
    }

    // ═══════════════════════════════════════════════════════════════
    // CONSTRUCTEUR
    // ═══════════════════════════════════════════════════════════════

    /**
     * @dev Déploie une nouvelle partie avec mise
     * @param _nombreSecret Nombre à deviner (1-100)
     * @param _joueurB Adresse du joueur qui doit deviner
     * @param _essaisMax Nombre maximum d'essais autorisés (1-50)
     * @notice Le joueur A doit envoyer de l'ETH lors du déploiement
     */
    constructor(uint8 _nombreSecret, address payable _joueurB, uint8 _essaisMax) payable {
        require(_nombreSecret >= 1 && _nombreSecret <= 100, "Le nombre doit etre entre 1 et 100");
        require(_joueurB != address(0), "Adresse joueur B invalide");
        require(_joueurB != msg.sender, "Les joueurs A et B doivent etre differents");
        require(_essaisMax >= 1 && _essaisMax <= 50, "Essais max doit etre entre 1 et 50");
        require(msg.value > 0, "Le joueur A doit miser de l'ETH");

        joueurA = payable(msg.sender);
        joueurB = _joueurB;
        nombreSecret = _nombreSecret;
        essaisMax = _essaisMax;
        miseA = msg.value;
        pot = miseA;

        emit PartieCreee(joueurA, joueurB, essaisMax, miseA);
    }

    // ═══════════════════════════════════════════════════════════════
    // FONCTIONS PRINCIPALES
    // ═══════════════════════════════════════════════════════════════

    /**
     * @dev Le joueur B rejoint la partie en misant
     * @notice La mise doit être égale à celle du joueur A
     */
    function rejoindre() external payable seulementB partieEnCours {
        require(!joueurBARejoint, "Le joueur B a deja rejoint");
        require(msg.value == miseA, "La mise doit etre egale a celle du joueur A");

        miseB = msg.value;
        pot += miseB;
        joueurBARejoint = true;

        emit JoueurBARejoint(joueurB, miseB, pot);
    }

    /**
     * @dev Le joueur B propose un nombre
     * @param _proposition Nombre proposé (1-100)
     * @return La réponse du contrat
     */
    function proposer(uint8 _proposition) external seulementB partieEnCours joueurBDoitRejoindre returns (Reponse) {
        require(_proposition >= 1 && _proposition <= 100, "La proposition doit etre entre 1 et 100");
        require(essaisUtilises < essaisMax, "Plus d'essais disponibles");

        essaisUtilises++;
        uint8 nbEssaisRestants = essaisMax - essaisUtilises;

        // Comparaison avec le nombre secret
        if (_proposition < nombreSecret) {
            derniereReponse = Reponse.PLUS_GRAND;
            emit Proposition(msg.sender, _proposition, derniereReponse, nbEssaisRestants);
            
            if (nbEssaisRestants == 0) {
                _terminerEtPayer(joueurA, "Joueur B a epuise ses essais");
            }
        } 
        else if (_proposition > nombreSecret) {
            derniereReponse = Reponse.PLUS_PETIT;
            emit Proposition(msg.sender, _proposition, derniereReponse, nbEssaisRestants);
            
            if (nbEssaisRestants == 0) {
                _terminerEtPayer(joueurA, "Joueur B a epuise ses essais");
            }
        } 
        else {
            // B a trouvé le bon nombre !
            derniereReponse = Reponse.CORRECT;
            emit Proposition(msg.sender, _proposition, derniereReponse, nbEssaisRestants);
            _terminerEtPayer(joueurB, "Joueur B a trouve le nombre");
        }

        return derniereReponse;
    }

    // ═══════════════════════════════════════════════════════════════
    // FONCTIONS INTERNES
    // ═══════════════════════════════════════════════════════════════

    /**
     * @dev Termine la partie et transfère le pot au gagnant
     */
    function _terminerEtPayer(address payable _gagnant, string memory _raison) internal {
        require(!termine, "Partie deja terminee");
        
        termine = true;
        gagnant = _gagnant;
        raisonFin = _raison;
        
        uint256 montant = pot;
        gainGagnant = montant;
        pot = 0; // Protection contre ré-entrance
        
        // Transfert sécurisé
        (bool success, ) = _gagnant.call{value: montant}("");
        require(success, "Echec du transfert");
        
        emit PartieTerminee(_gagnant, _raison, montant);
    }

    // ═══════════════════════════════════════════════════════════════
    // FONCTIONS DE LECTURE
    // ═══════════════════════════════════════════════════════════════

    /**
     * @dev Retourne la dernière réponse sous forme de texte
     */
    function derniereReponseTexte() external view returns (string memory) {
        if (essaisUtilises == 0) return "AUCUNE";
        if (derniereReponse == Reponse.PLUS_PETIT) return "PLUS_PETIT";
        if (derniereReponse == Reponse.PLUS_GRAND) return "PLUS_GRAND";
        return "CORRECT";
    }

    /**
     * @dev Retourne le nombre d'essais restants
     */
    function essaisRestants() external view returns (uint8) {
        return essaisMax - essaisUtilises;
    }

    /**
     * @dev Retourne l'état de base de la partie (pour la DApp)
     */
    function etat() external view returns (
        bool _termine,
        uint8 _essaisUtilises,
        uint8 _essaisMax,
        string memory _derniereReponse,
        address _gagnant,
        string memory _raison
    ) {
        return (
            termine,
            essaisUtilises,
            essaisMax,
            this.derniereReponseTexte(),
            gagnant,
            raisonFin
        );
    }

    /**
     * @dev Retourne les informations financières
     */
    function infoMises() external view returns (
        uint256 _miseA,
        uint256 _miseB,
        uint256 _pot,
        uint256 _gainGagnant,
        bool _joueurBARejoint
    ) {
        return (miseA, miseB, pot, gainGagnant, joueurBARejoint);
    }

    // Pour recevoir ETH si nécessaire
    receive() external payable {}
}
