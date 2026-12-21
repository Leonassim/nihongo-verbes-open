import {parse} from "./git-progress.mjs";

export const DEFAULT_REPO="nihongo-progress";
export function repoName(owner, name=DEFAULT_REPO){
 const user=owner.trim(), repo=name.trim();
 if(!/^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$/.test(user))
   throw Error("Indique ton nom d’utilisateur GitHub (sans @ ni URL).");
 if(!/^[A-Za-z0-9_.-]{1,100}$/.test(repo)||repo==="."||repo==="..")
   throw Error("Le nom du dépôt est invalide.");
 return user+"/"+repo;
}
export function setupLinks(owner,name=DEFAULT_REPO){
 const repo=repoName(owner,name),[user,slug]=repo.split("/");
 return {
  repo,
  create:"https://github.com/new?"+new URLSearchParams({name:slug}),
  token:"https://github.com/settings/personal-access-tokens/new?"+new URLSearchParams({name:"Nihongo",target_name:user,expires_in:"90",contents:"write"})
 };
}
export function composeConnection(owner,name,token,existing=""){
 const repo=repoName(owner,name);
 const value=token.trim();
 if(!/^(github_pat_|ghp_)[A-Za-z0-9_]+$/.test(value))
   throw Error("Colle le jeton GitHub complet (commençant par github_pat_).");
 const connection=repo+":"+value;
 parse(connection);
 if(existing && parse(existing).repo.toLowerCase()!==repo.toLowerCase())
   throw Error("Cet appareil est déjà relié à un autre dépôt. Pour éviter de mélanger les progressions, le changement de dépôt est bloqué.");
 return connection;
}
export function pairingError(error){
 const status=error?.status;
 if(status===401) return "Jeton refusé ou expiré. Crée un nouveau jeton et réessaie.";
 if(status===404) return "Dépôt introuvable ou inaccessible. Vérifie ton nom GitHub, le dépôt et sa sélection dans le jeton.";
 if(status===403) return "Accès refusé. Vérifie que Contents est réglé sur Read and write et que le jeton est toujours valide.";
 if(status===409||status===422) return "Impossible d’écrire dans le dépôt. Vérifie qu’il contient un README et réessaie.";
 if(status===429) return "GitHub limite temporairement les requêtes. Réessaie dans un moment.";
 if(error instanceof TypeError) return "Connexion réseau indisponible. Ta progression locale est conservée.";
 return error?.message||"Connexion impossible. Réessaie.";
}
