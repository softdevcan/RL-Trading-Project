/* Oturum bittiyse acik kalan sekme sessizce bayatlamaz (Faz 12 C1, U24).
 *
 * Pano geri cagirmasi 401 donerse sayfa bir kez yenilenir. Yenileme bir tarayici gezinmesidir: oturum surduru-
 * lebiliyorsa sayfa acilir, surdurulemiyorsa sunucu /login?next=<bu sayfa> adresine yonlendirir. Kural tek yerde,
 * sunucudaki oturum kapisinda; burada yalniz yenileme var. 15 sn icinde ikinci kez yenilenmez (dongu olmasin). */
(function () {
  var KEY = "rlt-session-reload";
  var realFetch = window.fetch;
  window.fetch = function (input) {
    var url = typeof input === "string" ? input : (input && input.url) || "";
    return realFetch.apply(this, arguments).then(function (resp) {
      if (resp.status === 401 && url.indexOf("_dash-update-component") !== -1) {
        var last = Number(sessionStorage.getItem(KEY) || 0);
        if (Date.now() - last > 15000) {
          sessionStorage.setItem(KEY, String(Date.now()));
          window.location.reload();
        }
      }
      return resp;
    });
  };
})();
