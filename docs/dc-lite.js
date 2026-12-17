/* Tiny renderer for the ScoutVision demo pages: {{holes}}, data-for / data-if templates, on* events. */
(function () {
  "use strict";
  var SVG = "http://www.w3.org/2000/svg";
  var HOLE = /\{\{\s*([^}]+?)\s*\}\}/g, WHOLE = /^\{\{\s*([^}]+?)\s*\}\}$/;
  function DCLogic(props) { this.props = props || {}; this.state = {}; }
  DCLogic.prototype.setState = function (patch) {
    Object.assign(this.state, typeof patch === "function" ? patch(this.state) : patch);
    if (window.__dcRender) window.__dcRender();
  };
  DCLogic.prototype.forceUpdate = function () { if (window.__dcRender) window.__dcRender(); };
  window.DCLogic = DCLogic;
  function get(scope, path) {
    if (path === "true") return true;
    if (path === "false") return false;
    if (/^-?\d+(\.\d+)?$/.test(path)) return +path;
    var v = scope, parts = path.split(".");
    for (var i = 0; i < parts.length; i++) { if (v == null) return undefined; v = v[parts[i]]; }
    return v;
  }
  function interp(s, scope) { return s.replace(HOLE, function (_, p) { var v = get(scope, p); return v == null ? "" : String(v); }); }
  function kids(n) { return n.content ? n.content.childNodes : n.childNodes; }
  function renderAll(src, scope, out) { var k = kids(src); for (var i = 0; i < k.length; i++) renderNode(k[i], scope, out); }
  function renderNode(n, scope, out) {
    if (n.nodeType === 3) { out.appendChild(document.createTextNode(interp(n.nodeValue, scope))); return; }
    if (n.nodeType !== 1) return;
    var tag = n.localName;
    if (tag === "template" && n.hasAttribute("data-for")) {
      var list = get(scope, n.getAttribute("data-for")) || [], as = n.getAttribute("data-as") || "item";
      list.forEach(function (it, i) { var s = Object.create(scope); s[as] = it; s.$index = i; renderAll(n, s, out); });
      return;
    }
    if (tag === "template" && n.hasAttribute("data-if")) { if (get(scope, n.getAttribute("data-if"))) renderAll(n, scope, out); return; }
    var el = n.namespaceURI === SVG ? document.createElementNS(SVG, tag) : document.createElement(tag);
    var value, hasValue = false;
    for (var j = 0; j < n.attributes.length; j++) {
      var a = n.attributes[j], m = a.value.match(WHOLE);
      if (a.name.indexOf("hint-") === 0) continue;
      if (a.name.indexOf("on") === 0) { var fn = m ? get(scope, m[1]) : null; if (typeof fn === "function") el.addEventListener(a.name.slice(2), fn); continue; }
      var val = m ? get(scope, m[1]) : interp(a.value, scope);
      if (a.name === "value" && (tag === "select" || tag === "input")) { value = val; hasValue = true; continue; }
      if (val === false || val == null) continue;
      el.setAttribute(a.name, val === true ? "" : String(val));
    }
    renderAll(n, scope, el);
    if (hasValue) el.value = value;
    out.appendChild(el);
  }
  window.dcMount = function (Comp) {
    var tpl = document.getElementById("dc-tpl"), root = document.getElementById("dc-root"), comp = new Comp({});
    window.__dcRender = function () {
      var frag = document.createDocumentFragment();
      renderAll(tpl, comp.renderVals(), frag);
      root.replaceChildren(frag);
    };
    function fit() {
      var s = Math.min(window.innerWidth / 1280, 1.5);
      root.style.transform = "scale(" + s + ")";
      root.style.left = Math.max(0, (window.innerWidth - 1280 * s) / 2) + "px";
      document.body.style.height = Math.ceil(720 * s) + "px";
    }
    window.addEventListener("resize", fit);
    window.__dcRender();
    fit();
  };
})();
