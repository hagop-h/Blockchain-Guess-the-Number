// SPDX-License-Identifier: GPL-3.0
pragma solidity ^0.8.20;

/*
    ╔═══════════════════════════════════════════════════════════════╗
    ║                    DEVINE NOMBRE - VERSION 3                  ║
    ║              Contrat Générique Multi-Parties                  ║
    ╠═══════════════════════════════════════════════════════════════╣
    ║  Règles:                                                      ║
    ║  - Un seul contrat déployé pour toutes les parties            ║
    ║  - Joueur A crée une partie avec un ID unique                 ║
    ║  - Joueur B rejoint une partie existante                      ║
    ║  - Supporte les mises ETH (optionnel)                         ║
    ║  - Plusieurs parties peuvent être jouées simultanément        ║
    ╚═══════════════════════════════════════════════════════════════╝
*/

contract DevineNombreV3 {

    // ═══════════════════════════════════════════════════════════════
    // STRUCTURES
    // ═══════════════════════════════════════════════════════════════

    struct Partie {
        address payable joueurA;       // Créateur
        address payable joueurB;       // Devineur
        uint8 nombreSecret;            // Nombre à deviner (1-100)
        uint8 essaisMax;               // Nombre maximum d'essais
        uint8 essaisUtilises;          // Compteur d'essais
        bool termine;                  // État de la partie
        bool joueurBARejoint;          // B a-t-il rejoint ?
        uint256 miseA;                 // Mise de A (peut être 0)
        uint256 miseB;                 // Mise de B
        uint256 pot;                   // Total des mises
        Reponse derniereReponse;       // Dernière réponse
        address gagnant;               // Gagnant
        string raisonFin;              // Raison de fin
        uint256 dateCreation;          // Timestamp de création
    }

    // ═══════════════════════════════════════════════════════════════
    // ÉNUMÉRATIONS
    // ═══════════════════════════════════════════════════════════════

    enum Reponse { AUCUNE, PLUS_PETIT, PLUS_GRAND, CORRECT }

    // ═══════════════════════════════════════════════════════════════
    // VARIABLES D'ÉTAT
    // ═══════════════════════════════════════════════════════════════

    // Mapping des parties par ID
    mapping(uint256 => Partie) public parties;
    
    // Compteur pour générer des IDs uniques
    uint256 public nombreParties;
    
    // Liste des parties d'un joueur
    mapping(address => uint256[]) public partiesJoueurA;
    mapping(address => uint256[]) public partiesJoueurB;

    // ═══════════════════════════════════════════════════════════════
    // ÉVÉNEMENTS
    // ═══════════════════════════════════════════════════════════════

    event PartieCreee(
        uint256 indexed partieId,
        address indexed joueurA, 
        address indexed joueurB, 
        uint8 essaisMax,
        uint256 mise,
        bool avecMise
    );
    
    event JoueurBARejoint(
        uint256 indexed partieId,
        address indexed joueurB,
        uint256 mise
    );
    
    event Proposition(
        uint256 indexed partieId,
        address indexed joueur, 
        uint8 nombre, 
        Reponse reponse, 
        uint8 essaisRestants
    );
    
    event PartieTerminee(
        uint256 indexed partieId,
        address indexed gagnant, 
        string raison,
        uint256 gain
    );

    // ═══════════════════════════════════════════════════════════════
    // MODIFICATEURS
    // ═══════════════════════════════════════════════════════════════

    modifier partieExiste(uint256 _partieId) {
        require(_partieId < nombreParties, "Cette partie n'existe pas");
        _;
    }

    modifier seulementBPartie(uint256 _partieId) {
        require(msg.sender == parties[_partieId].joueurB, "Seul le joueur B peut jouer");
        _;
    }

    modifier partieEnCours(uint256 _partieId) {
        require(!parties[_partieId].termine, "La partie est terminee");
        _;
    }

    modifier joueurBDoitRejoindre(uint256 _partieId) {
        // Si c'est une partie avec mise, B doit avoir rejoint
        if (parties[_partieId].miseA > 0) {
            require(parties[_partieId].joueurBARejoint, "Le joueur B doit d'abord rejoindre avec sa mise");
        }
        _;
    }

    // ═══════════════════════════════════════════════════════════════
    // FONCTIONS PRINCIPALES
    // ═══════════════════════════════════════════════════════════════

    /**
     * @dev Crée une nouvelle partie
     * @param _nombreSecret Nombre à deviner (1-100)
     * @param _joueurB Adresse du joueur qui doit deviner
     * @param _essaisMax Nombre maximum d'essais (1-50)
     * @return partieId L'ID de la partie créée
     * @notice Envoyer de l'ETH pour créer une partie avec mise
     */
    function creerPartie(
        uint8 _nombreSecret, 
        address payable _joueurB, 
        uint8 _essaisMax
    ) external payable returns (uint256 partieId) {
        require(_nombreSecret >= 1 && _nombreSecret <= 100, "Le nombre doit etre entre 1 et 100");
        require(_joueurB != address(0), "Adresse joueur B invalide");
        require(_joueurB != msg.sender, "Les joueurs A et B doivent etre differents");
        require(_essaisMax >= 1 && _essaisMax <= 50, "Essais max doit etre entre 1 et 50");

        partieId = nombreParties;
        nombreParties++;

        Partie storage p = parties[partieId];
        p.joueurA = payable(msg.sender);
        p.joueurB = _joueurB;
        p.nombreSecret = _nombreSecret;
        p.essaisMax = _essaisMax;
        p.miseA = msg.value;
        p.pot = msg.value;
        p.dateCreation = block.timestamp;
        p.derniereReponse = Reponse.AUCUNE;

        // Si pas de mise, B peut jouer directement
        if (msg.value == 0) {
            p.joueurBARejoint = true;
        }

        // Enregistrer dans les listes
        partiesJoueurA[msg.sender].push(partieId);
        partiesJoueurB[_joueurB].push(partieId);

        emit PartieCreee(partieId, msg.sender, _joueurB, _essaisMax, msg.value, msg.value > 0);

        return partieId;
    }

    /**
     * @dev Le joueur B rejoint une partie avec mise
     * @param _partieId ID de la partie à rejoindre
     */
    function rejoindre(uint256 _partieId) external payable 
        partieExiste(_partieId) 
        seulementBPartie(_partieId) 
        partieEnCours(_partieId) 
    {
        Partie storage p = parties[_partieId];
        
        require(!p.joueurBARejoint, "Le joueur B a deja rejoint");
        require(p.miseA > 0, "Cette partie n'a pas de mise");
        require(msg.value == p.miseA, "La mise doit etre egale a celle du joueur A");

        p.miseB = msg.value;
        p.pot += msg.value;
        p.joueurBARejoint = true;

        emit JoueurBARejoint(_partieId, msg.sender, msg.value);
    }

    /**
     * @dev Le joueur B propose un nombre
     * @param _partieId ID de la partie
     * @param _proposition Nombre proposé (1-100)
     * @return La réponse du contrat
     */
    function proposer(uint256 _partieId, uint8 _proposition) external 
        partieExiste(_partieId) 
        seulementBPartie(_partieId) 
        partieEnCours(_partieId)
        joueurBDoitRejoindre(_partieId)
        returns (Reponse) 
    {
        require(_proposition >= 1 && _proposition <= 100, "La proposition doit etre entre 1 et 100");
        
        Partie storage p = parties[_partieId];
        require(p.essaisUtilises < p.essaisMax, "Plus d'essais disponibles");

        p.essaisUtilises++;
        uint8 nbEssaisRestants = p.essaisMax - p.essaisUtilises;

        // Comparaison
        if (_proposition < p.nombreSecret) {
            p.derniereReponse = Reponse.PLUS_GRAND;
            emit Proposition(_partieId, msg.sender, _proposition, p.derniereReponse, nbEssaisRestants);
            
            if (nbEssaisRestants == 0) {
                _terminerPartie(_partieId, p.joueurA, "Joueur B a epuise ses essais");
            }
        } 
        else if (_proposition > p.nombreSecret) {
            p.derniereReponse = Reponse.PLUS_PETIT;
            emit Proposition(_partieId, msg.sender, _proposition, p.derniereReponse, nbEssaisRestants);
            
            if (nbEssaisRestants == 0) {
                _terminerPartie(_partieId, p.joueurA, "Joueur B a epuise ses essais");
            }
        } 
        else {
            p.derniereReponse = Reponse.CORRECT;
            emit Proposition(_partieId, msg.sender, _proposition, p.derniereReponse, nbEssaisRestants);
            _terminerPartie(_partieId, p.joueurB, "Joueur B a trouve le nombre");
        }

        return p.derniereReponse;
    }

    // ═══════════════════════════════════════════════════════════════
    // FONCTIONS INTERNES
    // ═══════════════════════════════════════════════════════════════

    function _terminerPartie(uint256 _partieId, address payable _gagnant, string memory _raison) internal {
        Partie storage p = parties[_partieId];
        require(!p.termine, "Partie deja terminee");
        
        p.termine = true;
        p.gagnant = _gagnant;
        p.raisonFin = _raison;

        uint256 gain = 0;
        
        // Paiement si mise
        if (p.pot > 0) {
            gain = p.pot;
            p.pot = 0;
            
            (bool success, ) = _gagnant.call{value: gain}("");
            require(success, "Echec du transfert");
        }

        emit PartieTerminee(_partieId, _gagnant, _raison, gain);
    }

    // ═══════════════════════════════════════════════════════════════
    // FONCTIONS DE LECTURE
    // ═══════════════════════════════════════════════════════════════

    /**
     * @dev Retourne les infos de base d'une partie (pour la DApp V1/V2 compatibilité)
     */
    function joueurA() external view returns (address) {
        require(nombreParties > 0, "Aucune partie");
        return parties[nombreParties - 1].joueurA;
    }

    function joueurB() external view returns (address) {
        require(nombreParties > 0, "Aucune partie");
        return parties[nombreParties - 1].joueurB;
    }

    function essaisMax() external view returns (uint8) {
        require(nombreParties > 0, "Aucune partie");
        return parties[nombreParties - 1].essaisMax;
    }

    function essaisUtilises() external view returns (uint8) {
        require(nombreParties > 0, "Aucune partie");
        return parties[nombreParties - 1].essaisUtilises;
    }

    function termine() external view returns (bool) {
        require(nombreParties > 0, "Aucune partie");
        return parties[nombreParties - 1].termine;
    }

    function gagnant() external view returns (address) {
        require(nombreParties > 0, "Aucune partie");
        return parties[nombreParties - 1].gagnant;
    }

    function raisonFin() external view returns (string memory) {
        require(nombreParties > 0, "Aucune partie");
        return parties[nombreParties - 1].raisonFin;
    }

    /**
     * @dev Retourne la dernière réponse d'une partie sous forme de texte
     */
    function derniereReponseTexte() external view returns (string memory) {
        require(nombreParties > 0, "Aucune partie");
        return _reponseTexte(nombreParties - 1);
    }

    function derniereReponseTextePartie(uint256 _partieId) external view partieExiste(_partieId) returns (string memory) {
        return _reponseTexte(_partieId);
    }

    function _reponseTexte(uint256 _partieId) internal view returns (string memory) {
        Reponse r = parties[_partieId].derniereReponse;
        if (r == Reponse.AUCUNE) return "AUCUNE";
        if (r == Reponse.PLUS_PETIT) return "PLUS_PETIT";
        if (r == Reponse.PLUS_GRAND) return "PLUS_GRAND";
        return "CORRECT";
    }

    /**
     * @dev Retourne l'état complet d'une partie
     */
    function etat() external view returns (
        bool _termine,
        uint8 _essaisUtilises,
        uint8 _essaisMax,
        string memory _derniereReponse,
        address _gagnant,
        string memory _raison
    ) {
        require(nombreParties > 0, "Aucune partie");
        return etatPartie(nombreParties - 1);
    }

    function etatPartie(uint256 _partieId) public view partieExiste(_partieId) returns (
        bool _termine,
        uint8 _essaisUtilises,
        uint8 _essaisMax,
        string memory _derniereReponse,
        address _gagnant,
        string memory _raison
    ) {
        Partie storage p = parties[_partieId];
        return (
            p.termine,
            p.essaisUtilises,
            p.essaisMax,
            _reponseTexte(_partieId),
            p.gagnant,
            p.raisonFin
        );
    }

    /**
     * @dev Retourne les infos de base d'une partie (joueurs et état)
     */
    function getPartieBase(uint256 _partieId) external view partieExiste(_partieId) returns (
        address _joueurA,
        address _joueurB,
        uint8 _essaisMax,
        uint8 _essaisUtilises,
        bool _termine,
        bool _joueurBARejoint
    ) {
        Partie storage p = parties[_partieId];
        return (
            p.joueurA,
            p.joueurB,
            p.essaisMax,
            p.essaisUtilises,
            p.termine,
            p.joueurBARejoint
        );
    }

    /**
     * @dev Retourne les infos de mises d'une partie
     */
    function getPartieMises(uint256 _partieId) external view partieExiste(_partieId) returns (
        uint256 _miseA,
        uint256 _miseB,
        uint256 _pot,
        string memory _derniereReponse
    ) {
        Partie storage p = parties[_partieId];
        return (
            p.miseA,
            p.miseB,
            p.pot,
            _reponseTexte(_partieId)
        );
    }

    /**
     * @dev Retourne le résultat d'une partie terminée
     */
    function getResultat(uint256 _partieId) external view partieExiste(_partieId) returns (
        address _gagnant,
        string memory _raisonFin
    ) {
        Partie storage p = parties[_partieId];
        return (p.gagnant, p.raisonFin);
    }

    /**
     * @dev Retourne les IDs des parties d'un joueur A
     */
    function getPartiesJoueurA(address _joueur) external view returns (uint256[] memory) {
        return partiesJoueurA[_joueur];
    }

    /**
     * @dev Retourne les IDs des parties d'un joueur B
     */
    function getPartiesJoueurB(address _joueur) external view returns (uint256[] memory) {
        return partiesJoueurB[_joueur];
    }

    /**
     * @dev Retourne le nombre d'essais restants pour une partie
     */
    function essaisRestants(uint256 _partieId) external view partieExiste(_partieId) returns (uint8) {
        return parties[_partieId].essaisMax - parties[_partieId].essaisUtilises;
    }

    // Pour recevoir ETH
    receive() external payable {}
}
