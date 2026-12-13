function enregistrerSession(idLocuteur, racine)
% ENREGISTRERSESSION  Guide un volontaire pour enregistrer deux mots dans trois langues.
%
%   enregistrerSession('L01')
%   enregistrerSession('L01', 'donnees/commandes')
%
% Entrées
%   idLocuteur : identifiant ANONYME du volontaire ('L01', 'L02', ...)
%   racine     : dossier de sortie (défaut : donnees/commandes)
% Sorties (fichiers)
%   <racine>/<idLocuteur>/<idLocuteur>_<concept>_<langue>_<rep>.wav   16 kHz, mono, 16 bits
%       exemple : L01_on_wo_03.wav
%   <racine>/metadonnees.csv                                          une ligne par fichier
%
% Chaque mot est dit NREP fois, dans un ordre mélangé, plus des essais « silence »
% et des mots « inconnu » pour mesurer les fausses alarmes.
% Règle d'utilisation des répétitions (à garder dans le rapport) :
%   rep 1 à 5 = enrôlement et références ; rep 6 à 8 = test.
%
% AVANT LA PREMIERE SESSION : remplir la liste mots et la liste autresMots ci-dessous
% (le script refuse de démarrer tant qu'il reste 'A_REMPLIR').
% Identifiants : lettres minuscules sans accent, sans espace.

    if nargin < 2
        racine = fullfile('donnees', 'commandes');
    end

    % ---------------------------------------------------------------- à adapter
    concepts = {'on', 'off'};          % les deux significations (identifiants)
    langues  = {'fr', 'wo', 'pu'};     % français, wolof, pulaar
    % mots{i, j} : le mot dit pour le concept i dans la langue j (écrit sans accent)
    mots = { 'allume_toi', 'takkal', 'Houbbu';     % concept 1 : fr, wo, pu
             'eteint_toi', 'fayal', 'gnif' };   % concept 2 : fr, wo, pu
    % Mots « inconnu » : de préférence dans les trois langues (par exemple 2 en
    % français, 2 en wolof, 1 en pulaar), pour ne pas favoriser une langue.
    autresMots = {'bonjour', 'aller', 'nieuweul', 'demal', 'gnam'};
    nRep       = 8;      % répétitions par mot (5 enrôlement + 3 test)
    nSilence   = 3;      % essais « ne rien dire »
    fs         = 16000;  % fréquence d'échantillonnage
    dureeEssai = 2.0;    % secondes enregistrées par essai
    % ---------------------------------------------------------------------------

    if any(strcmp([mots(:); autresMots(:)], 'A_REMPLIR'))
        error('Remplir les listes mots et autresMots avant la premiere session.');
    end

    dossier = fullfile(racine, idLocuteur);
    if ~exist(dossier, 'dir')
        mkdir(dossier);
    end

    fprintf('\n=== Session %s ===\n', idLocuteur);
    accord = input('Le volontaire a-t-il signe le consentement ? (o/n) ', 's');
    if ~strcmpi(accord, 'o')
        disp('Session annulee : pas de consentement.');
        return;
    end
    micro = input('Appareil d''enregistrement (ex : PC_Dell) : ', 's');
    lieu  = input('Lieu (ex : chambre_calme) : ', 's');

    % Liste des essais : {identifiant, texte affiché, numéro de répétition}
    essais = cell(0, 3);
    for c = 1:numel(concepts)
        for l = 1:numel(langues)
            id    = [concepts{c} '_' langues{l}];
            texte = sprintf('%s   (%s)', mots{c, l}, upper(langues{l}));
            for r = 1:nRep
                essais(end+1, :) = {id, texte, r};                %#ok<AGROW>
            end
        end
    end
    for r = 1:nSilence
        essais(end+1, :) = {'silence', '(ne rien dire)', r};      %#ok<AGROW>
    end
    for m = 1:numel(autresMots)
        essais(end+1, :) = {'inconnu', autresMots{m}, m};         %#ok<AGROW>
    end
    rng(sum(double(idLocuteur)));                  % ordre mélangé mais reproductible
    essais = essais(randperm(size(essais, 1)), :);

    csv = fullfile(racine, 'metadonnees.csv');
    nouveau = ~isfile(csv);
    fid = fopen(csv, 'a');
    if nouveau
        fprintf(fid, 'locuteur,commande,rep,fichier,appareil,lieu,mot\n');
    end

    nTotal = size(essais, 1);
    for k = 1:nTotal
        [id, texte, rep] = essais{k, :};
        fichier = sprintf('%s_%s_%02d.wav', idLocuteur, id, rep);
        chemin  = fullfile(dossier, fichier);
        valide = false;
        while ~valide
            fprintf('\n[%d/%d]  Dites : %s\n', k, nTotal, upper(texte));
            input('   Appuyez sur Entree, puis parlez... ', 's');
            rec = audiorecorder(fs, 16, 1);
            recordblocking(rec, dureeEssai);
            x = getaudiodata(rec);
            pic = max(abs(x));
            if ~strcmp(id, 'silence') && pic < 0.02
                disp('   Trop faible ou muet : on recommence.');
            elseif pic >= 0.99
                disp('   Sature (trop fort ou trop proche du micro) : on recommence.');
            else
                audiowrite(chemin, x, fs);
                fprintf(fid, '%s,%s,%d,%s,%s,%s,%s\n', idLocuteur, id, rep, fichier, micro, lieu, strtrim(texte));
                valide = true;
            end
        end
    end
    fclose(fid);
    fprintf('\nSession terminee : %d fichiers dans %s\n', nTotal, dossier);
end
