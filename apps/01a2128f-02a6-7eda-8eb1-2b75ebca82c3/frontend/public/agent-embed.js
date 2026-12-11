(function () {
  if (window.atlasAgentEmbedLoaded) return;
  window.atlasAgentEmbedLoaded = true;

  var CONFIG_PATH = "/_atlas/agent-embed-config.json";
  var HEX_PATTERN = /^#([0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$/;
  var FUNC_COLOR_PATTERN = /^(oklch|rgb|rgba|hsl|hsla)\([0-9a-zA-Z.%\/,\s+-]+\)$/;
  var DEFAULT_ACCENT = "#0284c7";
  var DEFAULT_ACCENT_FG = "#ffffff";

  function readMetaColor(name) {
    var el = document.querySelector('meta[name="' + name + '"]');
    var val = el && typeof el.content === "string" ? el.content.trim() : "";
    if (!val || val.length > 64) return "";
    return HEX_PATTERN.test(val) || FUNC_COLOR_PATTERN.test(val) ? val : "";
  }

  var accent = readMetaColor("atlas-agent-accent") || DEFAULT_ACCENT;
  var accentFg = readMetaColor("atlas-agent-accent-foreground") || DEFAULT_ACCENT_FG;
  var background = readMetaColor("atlas-agent-background");
  var foreground = readMetaColor("atlas-agent-foreground");

  // When in iframe (Build preview), post theme colors to parent and exit. The
  // preview hosts the assistant itself and relays the conversation it shows
  // here, so listeners on this window see the same event the widget dispatches.
  if (window.self !== window.top) {
    try {
      var origin = document.referrer ? new URL(document.referrer).origin : null;
      if (origin && window.parent) {
        window.parent.postMessage({ type: "atlas-agent-accent", accent: accent, foreground: accentFg, background: background, textColor: foreground }, origin);
        window.addEventListener("message", function (event) {
          if (event.source !== window.parent || event.origin !== origin) return;
          if (!event.data || event.data.type !== "atlas-agent-thread-selected" || typeof event.data.agentId !== "string" || typeof event.data.threadId !== "string") return;
          window.dispatchEvent(new CustomEvent("atlas-agent-thread-selected", { detail: { agentId: event.data.agentId, threadId: event.data.threadId } }));
        });
      }
    } catch (_e) {}
    return;
  }

  // sessionFor assembles the session an app presents to an agent from the
  // sessions its sign-in issued, exactly as runtimes assemble theirs
  // (pkg/targetsessions): the claims are rebuilt as canonical JSON with sorted
  // keys and every character from DEL up escaped, then joined with the
  // signature the issuer made with the agent's own key. It returns "" when the
  // sessions hold none for that call.
  function sessionFor(targets, appId, agentId) {
    var bundle = JSON.parse(new TextDecoder().decode(fromBase64url(targets)));
    var names = bundle.n;
    for (var c = 0; c < bundle.e.length; c++) {
      var caller = names[bundle.e[c][0]];
      var target = names[bundle.e[c][1]];
      if (caller.charAt(0) !== "a" || target.charAt(0) !== "g" || caller.charAt(1) !== target.charAt(1)) continue;
      if (nodeId(caller) !== appId || nodeId(target) !== agentId) continue;
      var person = bundle.c;
      var claims = { agent: agentId, calling_app: appId, email: person.email, exp: person.exp, iat: person.iat, name: person.name, org: person.org, sub: person.sub };
      var payload = JSON.stringify(claims).replace(/[\u007f-\uffff]/g, function (ch) {
        return "\\u" + ("000" + ch.charCodeAt(0).toString(16)).slice(-4);
      });
      return "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9." + btoa(payload).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "") + "." + bundle.e[c][2];
    }
    return "";
  }

  function fromBase64url(value) {
    var binary = atob(value.replace(/-/g, "+").replace(/_/g, "/"));
    var bytes = new Uint8Array(binary.length);
    for (var i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
    return bytes;
  }

  // nodeId reads the UUID a node name ends with: a kind letter, an
  // environment letter for apps and agents, then the UUID's bytes in base64url.
  function nodeId(name) {
    var bytes = fromBase64url(name.slice(2));
    var hex = "";
    for (var i = 0; i < bytes.length; i++) hex += ("0" + bytes[i].toString(16)).slice(-2);
    return hex.slice(0, 8) + "-" + hex.slice(8, 12) + "-" + hex.slice(12, 16) + "-" + hex.slice(16, 20) + "-" + hex.slice(20);
  }

  async function init() {
    var config = null;
    try {
      var response = await fetch(CONFIG_PATH, { credentials: "include", headers: { Accept: "application/json" } });
      if (response.ok && (response.headers.get("content-type") || "").includes("application/json")) {
        config = await response.json();
      }
    } catch (_e) {
      return;
    }

    // TEMPORARY: An app on this loader whose Sandbox is still on the
    // organization's key signs its person in without targets, and its router
    // answers with the agent token main's loader opened the widget with; the
    // widget opens with that token alone, as main's loader did. Delete this
    // block once Falcon's
    //
    //     SELECT e.target_kind, e.target_id, e.environment FROM organization_key_environments e
    //     WHERE (e.target_kind = 'app' AND EXISTS (SELECT 1 FROM apps a WHERE a.id = e.target_id AND a.deleted_at IS NULL))
    //        OR (e.target_kind = 'agent' AND EXISTS (SELECT 1 FROM agents g WHERE g.id = e.target_id AND g.deleted_at IS NULL))
    //
    // returns no rows and the update-source-mlflow-servers and
    // update-source-automation-runtimes rollouts and migrate-session-keys with
    // kind mcp_server have each run to done.
    if (config && config.enabled && !config.targets && config.agent_token && config.agent_id && config.app_agent_id && config.agent_url) {
      var organizationKeyFrameUrl = new URL(config.agent_url.trim(), window.location.href);
      organizationKeyFrameUrl.searchParams.set("token", config.agent_token.trim());
      if (typeof window.atlasAgentWidget === "function") {
        window.atlasAgentWidget({ agentId: config.agent_id.trim(), appAgentId: config.app_agent_id.trim(), agentName: (config.agent_name || "Atlas Agent").trim(), frameUrl: organizationKeyFrameUrl.toString(), accent: accent, accentFg: accentFg, background: background, foreground: foreground });
      }
      return;
    }

    if (!config || !config.enabled || !config.app_id || !config.agent_id || !config.app_agent_id || !config.agent_url || !config.targets) return;

    var agentId = config.agent_id.trim();
    var appAgentId = config.app_agent_id.trim();
    var agentName = (config.agent_name || "Atlas Agent").trim();
    var agentUrl = config.agent_url.trim();
    // The person's sign-in to this app issued the session the app reaches the
    // agent with among the sessions for its calls, and those go with the
    // agent's sign-in too, so the agent can make its own calls for them.
    var targets = config.targets.trim();
    var agentToken;
    try {
      agentToken = sessionFor(targets, config.app_id.trim(), agentId);
    } catch (_e) {
      return;
    }
    // A person who may not use the agent was issued no session for it.
    if (!agentToken) return;
    var frameUrl = new URL(agentUrl, window.location.href);
    frameUrl.searchParams.set("token", agentToken);
    frameUrl.searchParams.set("targets", targets);
    frameUrl = frameUrl.toString();

    // Wait for the widget script to be available
    if (typeof window.atlasAgentWidget === "function") {
      window.atlasAgentWidget({ agentId: agentId, appAgentId: appAgentId, agentName: agentName, frameUrl: frameUrl, accent: accent, accentFg: accentFg, background: background, foreground: foreground });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, { once: true });
  } else {
    void init();
  }
})();
