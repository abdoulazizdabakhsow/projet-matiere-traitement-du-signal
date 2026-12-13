function T = chargerCommandes(racine)
% CHARGERCOMMANDES  Liste les enregistrements du corpus de commandes dans une table.
%
%   T = chargerCommandes('donnees/commandes')
%
% Entrée
%   racine : dossier contenant un sous-dossier par locuteur (L01, L02, ...)
% Sortie
%   T : table avec les colonnes (toutes de type string, sauf rep)
%       locuteur : 'L01'
%       commande : 'on_wo' (concept et langue), ou 'silence', 'inconnu'
%       concept  : 'on'  (pour silence et inconnu : identique à commande)
%       langue   : 'wo'  (vide pour silence et inconnu)
%       rep      : numéro de répétition (double)
%       chemin   : chemin complet du fichier
%
% Les noms de fichiers suivent le motif <locuteur>_<commande>_<rep>.wav,
% par exemple L01_on_wo_03.wav.
%
% Exemple : validation croisée par locuteur
%   T = chargerCommandes(fullfile('donnees', 'commandes'));
%   locuteurs = unique(T.locuteur);
%   for k = 1:numel(locuteurs)
%       test = T(T.locuteur == locuteurs(k), :);   % on teste sur ce locuteur
%       app  = T(T.locuteur ~= locuteurs(k), :);   % on apprend sur les autres
%   end

    f = dir(fullfile(racine, '**', '*.wav'));
    n = numel(f);
    loc = strings(n, 1);
    cmd = strings(n, 1);
    concept = strings(n, 1);
    langue = strings(n, 1);
    rep = zeros(n, 1);
    chemin = strings(n, 1);
    ok = false(n, 1);

    for k = 1:n
        t = regexp(f(k).name, '^(L\d+)_([a-z0-9_]+)_(\d+)\.wav$', 'tokens', 'once');
        if ~isempty(t)
            loc(k)    = t{1};
            cmd(k)    = t{2};
            rep(k)    = str2double(t{3});
            chemin(k) = string(fullfile(f(k).folder, f(k).name));
            parties   = split(string(t{2}), "_");
            if numel(parties) == 2
                concept(k) = parties(1);
                langue(k)  = parties(2);
            else
                concept(k) = string(t{2});
            end
            ok(k) = true;
        end
    end

    T = table(loc(ok), cmd(ok), concept(ok), langue(ok), rep(ok), chemin(ok), ...
        'VariableNames', {'locuteur', 'commande', 'concept', 'langue', 'rep', 'chemin'});

    fprintf('%d fichiers, %d locuteurs, %d classes\n', height(T), ...
        numel(unique(T.locuteur)), numel(unique(T.commande)));
    if n > height(T)
        fprintf('Attention : %d fichiers ignores (nom hors motif).\n', n - height(T));
    end
end
