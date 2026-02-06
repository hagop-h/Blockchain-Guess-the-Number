// SPDX-License-Identifier: GPL-3.0
pragma solidity ^0.8.20;

/*
    ╔═══════════════════════════════════════════════════════════════╗
    ║                    DEVINE NOMBRE - VERSION 1                  ║
    ║                      Jeu de Base Simple                       ║
    ╠═══════════════════════════════════════════════════════════════╣
    ║  Règles:                                                      ║
    ║  - Joueur A déploie le contrat avec un nombre secret (1-100)  ║
    ║  - Joueur A définit l'adresse du joueur B et le max d'essais  ║
    ║  - Joueur B propose des nombres                               ║
    ║  - Le contrat répond: PLUS_GRAND, PLUS_PETIT ou CORRECT       ║
    ║  - Si B trouve → B gagne                                      ║
    ║  - Si B épuise ses essais → A gagne                           ║
    ╚═══════════════════════════════════════════════════════════════╝
*/

contract DevineNombreV1 {

    // ═══════════════════════════════════════════════════════════════
    // VARIABLES D'ÉTAT
    // ═══════════════════════════════════════════════════════════════

    address public joueurA;           // Créateur de la partie
    address public joueurB;           // Joueur qui devine
    uint8 private nombreSecret;       // Nombre à deviner (1-100)
    uint8 public essaisMax;           // Nombre maximum d'essais
    uint8 public essaisUtilises;      // Compteur d'essais
    bool public termine;              // État de la partie
    
    // Résultat de la partie
    address public gagnant;
    string public raisonFin;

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
        uint8 essaisMax
    );
    
    event Proposition(
        address indexed joueur, 
        uint8 nombre, 
        Reponse reponse, 
        uint8 essaisRestants
    );
    
    event PartieTerminee(
        address indexed gagnant, 
        string raison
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

    // ═══════════════════════════════════════════════════════════════
    // CONSTRUCTEUR
    // ═══════════════════════════════════════════════════════════════

    /**
     * @dev Déploie une nouvelle partie
     * @param _nombreSecret Nombre à deviner (1-100)
     * @param _joueurB Adresse du joueur qui doit deviner
     * @param _essaisMax Nombre maximum d'essais autorisés (1-50)
     */
    constructor(uint8 _nombreSecret, address _joueurB, uint8 _essaisMax) {
        require(_nombreSecret >= 1 && _nombreSecret <= 100, "Le nombre doit etre entre 1 et 100");
        require(_joueurB != address(0), "Adresse joueur B invalide");
        require(_joueurB != msg.sender, "Les joueurs A et B doivent etre differents");
        require(_essaisMax >= 1 && _essaisMax <= 50, "Essais max doit etre entre 1 et 50");

        joueurA = msg.sender;
        joueurB = _joueurB;
        nombreSecret = _nombreSecret;
        essaisMax = _essaisMax;

        emit PartieCreee(joueurA, joueurB, essaisMax);
    }

    // ═══════════════════════════════════════════════════════════════
    // FONCTION PRINCIPALE
    // ═══════════════════════════════════════════════════════════════

    /**
     * @dev Le joueur B propose un nombre
     * @param _proposition Nombre proposé (1-100)
     * @return La réponse du contrat
     */
    function proposer(uint8 _proposition) external seulementB partieEnCours returns (Reponse) {
        require(_proposition >= 1 && _proposition <= 100, "La proposition doit etre entre 1 et 100");
        require(essaisUtilises < essaisMax, "Plus d'essais disponibles");

        essaisUtilises++;
        uint8 nbEssaisRestants = essaisMax - essaisUtilises;

        // Comparaison avec le nombre secret
        if (_proposition < nombreSecret) {
            derniereReponse = Reponse.PLUS_GRAND;
            emit Proposition(msg.sender, _proposition, derniereReponse, nbEssaisRestants);
            
            // Vérifier si c'était le dernier essai
            if (nbEssaisRestants == 0) {
                _terminerPartie(joueurA, "Joueur B a epuise ses essais");
            }
        } 
        else if (_proposition > nombreSecret) {
            derniereReponse = Reponse.PLUS_PETIT;
            emit Proposition(msg.sender, _proposition, derniereReponse, nbEssaisRestants);
            
            // Vérifier si c'était le dernier essai
            if (nbEssaisRestants == 0) {
                _terminerPartie(joueurA, "Joueur B a epuise ses essais");
            }
        } 
        else {
            // B a trouvé le bon nombre !
            derniereReponse = Reponse.CORRECT;
            emit Proposition(msg.sender, _proposition, derniereReponse, nbEssaisRestants);
            _terminerPartie(joueurB, "Joueur B a trouve le nombre");
        }

        return derniereReponse;
    }

    // ═══════════════════════════════════════════════════════════════
    // FONCTIONS INTERNES
    // ═══════════════════════════════════════════════════════════════

    function _terminerPartie(address _gagnant, string memory _raison) internal {
        termine = true;
        gagnant = _gagnant;
        raisonFin = _raison;
        emit PartieTerminee(_gagnant, _raison);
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
     * @dev Retourne l'état complet de la partie (pour la DApp)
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
}
