(function () {
  "use strict";

  var config = window.RobloxBrowserConfig || {};
  var apiBase = (config.apiBase || "").replace(/\/$/, "");
  var staticOnly = config.staticOnly === true;
  var staticMessage =
    "This GitHub Pages build is static. Run web/server.py on a computer to enable live Roblox data.";
  var currentScreen = "home";
  var previousScreen = "games";
  var activeSortId = "";
  var gamesById = {};
  var categories = [];
  var screenIds = ["home", "games", "search", "details"];

  function byId(id) {
    return document.getElementById(id);
  }

  function request(path, callback) {
    var xhr = new XMLHttpRequest();
    xhr.open("GET", apiBase + path, true);
    xhr.onreadystatechange = function () {
      if (xhr.readyState !== 4) {
        return;
      }
      var result;
      try {
        result = JSON.parse(xhr.responseText);
      } catch (error) {
        callback(new Error("The server returned an invalid response."));
        return;
      }
      if (xhr.status < 200 || xhr.status >= 300) {
        callback(new Error(result.error || "Request failed (HTTP " + xhr.status + ")."));
        return;
      }
      callback(null, result);
    };
    xhr.onerror = function () {
      callback(new Error("Could not reach the web server."));
    };
    xhr.send(null);
  }

  function showScreen(name) {
    var i;
    currentScreen = name;
    for (i = 0; i < screenIds.length; i += 1) {
      byId(screenIds[i] + "-screen").className =
        screenIds[i] === name ? "screen" : "screen hidden";
    }
    byId("nav-home").className = name === "home" ? "nav-button active" : "nav-button";
    byId("nav-games").className =
      name === "games" || name === "details" && previousScreen === "games"
        ? "nav-button active"
        : "nav-button";
    byId("nav-search").className =
      name === "search" || name === "details" && previousScreen === "search"
        ? "nav-button active"
        : "nav-button";
  }

  function setStatus(id, message, isError) {
    var element = byId(id);
    element.textContent = message || "";
    element.className = isError ? "status error" : "status";
  }

  function activateNav(name) {
    if (name === "games") {
      showScreen("games");
      if (staticOnly) {
        setStatus("status", staticMessage, true);
      } else if (!categories.length) {
        loadCategories();
      } else if (activeSortId) {
        loadCategory(activeSortId);
      }
    } else if (name === "search") {
      showScreen("search");
      setStatus("search-status", staticOnly ? staticMessage : "", staticOnly);
      byId("search-query").focus();
    } else {
      showScreen("home");
    }
  }

  function loadCategories() {
    if (staticOnly) {
      setStatus("status", staticMessage, true);
      return;
    }
    setStatus("status", "Loading live Roblox categories…", false);
    request("/api/sorts", function (error, result) {
      if (error) {
        setStatus("status", error.message, true);
        return;
      }
      categories = result.sorts || [];
      if (!categories.length) {
        setStatus("status", "Roblox did not return any categories.", true);
        return;
      }
      renderCategories();
      loadCategory(categories[0].sortId);
    });
  }

  function renderCategories() {
    var container = byId("categories");
    while (container.firstChild) {
      container.removeChild(container.firstChild);
    }
    categories.forEach(function (category) {
      var button = document.createElement("button");
      button.type = "button";
      button.className =
        category.sortId === activeSortId ? "category-button active" : "category-button";
      button.textContent = category.displayName;
      button.onclick = function () {
        loadCategory(category.sortId);
      };
      container.appendChild(button);
    });
  }

  function loadCategory(sortId) {
    activeSortId = sortId;
    renderCategories();
    byId("game-grid").innerHTML = "";
    setStatus("status", "Loading experiences…", false);
    request("/api/sort-content?sortId=" + encodeURIComponent(sortId), function (error, result) {
      if (error) {
        setStatus("status", error.message, true);
        return;
      }
      renderGames("game-grid", result.games || []);
      if (result.iconError) {
        setStatus("status", "Some experience images could not be loaded.", false);
      } else if (!(result.games || []).length) {
        setStatus("status", "No experiences were returned for this category.", false);
      } else {
        setStatus("status", "", false);
      }
    });
  }

  function renderGames(containerId, games) {
    var container = byId(containerId);
    container.innerHTML = "";
    gamesById = {};
    games.forEach(function (game) {
      var card = document.createElement("button");
      var name = document.createElement("span");
      var meta = document.createElement("span");
      var image;
      card.type = "button";
      card.className = "game-card";
      card.setAttribute("data-universe-id", String(game.universeId));
      card.setAttribute("aria-label", game.name + ", open details");
      if (game.imageUrl) {
        image = document.createElement("img");
        image.className = "game-image";
        image.alt = "";
        image.src = game.imageUrl;
        image.onerror = function () {
          var placeholder = document.createElement("span");
          placeholder.className = "game-image-placeholder";
          placeholder.textContent = "IMAGE UNAVAILABLE";
          this.parentNode.replaceChild(placeholder, this);
        };
        card.appendChild(image);
      } else {
        image = document.createElement("span");
        image.className = "game-image-placeholder";
        image.textContent = "IMAGE UNAVAILABLE";
        card.appendChild(image);
      }
      name.className = "game-name";
      name.textContent = game.name;
      meta.className = "game-meta";
      meta.textContent = numberText(game.playerCount) + " playing";
      card.appendChild(name);
      card.appendChild(meta);
      card.onclick = function () {
        openDetails(game);
      };
      gamesById[String(game.universeId)] = game;
      container.appendChild(card);
    });
  }

  function openDetails(game) {
    previousScreen = currentScreen === "search" ? "search" : "games";
    showScreen("details");
    byId("details-content").innerHTML = "";
    setStatus("details-status", "Loading experience details…", false);
    request("/api/game?universeId=" + encodeURIComponent(String(game.universeId)), function (
      error,
      result
    ) {
      if (error) {
        setStatus("details-status", error.message, true);
        return;
      }
      renderDetails(result.game, game.imageUrl || "");
      setStatus("details-status", "", false);
    });
  }

  function renderDetails(game, imageUrl) {
    var root = byId("details-content");
    var layout = document.createElement("div");
    var art = document.createElement("div");
    var copy = document.createElement("div");
    var title = document.createElement("h1");
    var description = document.createElement("p");
    var stats = document.createElement("div");
    var link = document.createElement("a");

    layout.className = "details-layout";
    art.className = "details-art";
    copy.className = "details-copy";
    title.textContent = game.name;
    description.textContent = game.description || "No description provided.";
    stats.className = "details-stats";
    stats.textContent =
      "By " +
      (game.creatorName || "Unknown creator") +
      " · " +
      numberText(game.playerCount) +
      " playing · " +
      numberText(game.visits) +
      " visits · " +
      (game.genre || "Genre unavailable");
    if (imageUrl) {
      var image = document.createElement("img");
      image.src = imageUrl;
      image.alt = "";
      art.appendChild(image);
    }
    link.className = "details-link";
    link.href =
      "https://www.roblox.com/games/" +
      encodeURIComponent(String(game.rootPlaceId)) +
      "/";
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = "OPEN ROBLOX EXPERIENCE";
    copy.appendChild(title);
    copy.appendChild(description);
    copy.appendChild(stats);
    copy.appendChild(link);
    layout.appendChild(art);
    layout.appendChild(copy);
    root.appendChild(layout);
  }

  function numberText(value) {
    var number = parseInt(value, 10);
    if (isNaN(number) || number < 0) {
      return "0";
    }
    if (number >= 1000000) {
      return (number / 1000000).toFixed(1) + "M";
    }
    if (number >= 1000) {
      return (number / 1000).toFixed(1) + "K";
    }
    return String(number);
  }

  function runSearch(query) {
    if (staticOnly) {
      setStatus("search-status", staticMessage, true);
      return;
    }
    if (!query) {
      setStatus("search-status", "Enter a search term.", true);
      return;
    }
    byId("search-grid").innerHTML = "";
    setStatus("search-status", "Searching live Roblox experiences…", false);
    request("/api/search?q=" + encodeURIComponent(query), function (error, result) {
      if (error) {
        setStatus("search-status", error.message, true);
        return;
      }
      renderGames("search-grid", result.games || []);
      if (result.iconError) {
        setStatus("search-status", "Some experience images could not be loaded.", false);
      } else if (!(result.games || []).length) {
        setStatus("search-status", "No matching experiences were returned.", false);
      } else {
        setStatus("search-status", "", false);
      }
    });
  }

  function moveFocus(keyCode) {
    var nodes = document.getElementsByTagName("*");
    var items = [];
    var current = document.activeElement;
    var currentRect;
    var horizontal = keyCode === 37 || keyCode === 39;
    var direction = keyCode === 37 || keyCode === 38 ? -1 : 1;
    var best = null;
    var bestScore = Infinity;
    var i;

    if (
      current &&
      current.tagName &&
      current.tagName.toLowerCase() === "input" &&
      horizontal
    ) {
      return false;
    }

    for (i = 0; i < nodes.length; i += 1) {
      var tag = nodes[i].tagName.toLowerCase();
      var rect = nodes[i].getBoundingClientRect();
      if (
        rect.right > rect.left &&
        rect.bottom > rect.top &&
        (tag === "button" || tag === "a" && nodes[i].href || tag === "input")
      ) {
        items.push(nodes[i]);
      }
    }
    if (!items.length) {
      return false;
    }
    if (items.indexOf(current) < 0) {
      items[0].focus();
      return true;
    }
    currentRect = current.getBoundingClientRect();
    for (i = 0; i < items.length; i += 1) {
      var candidate = items[i];
      var candidateRect;
      var primary;
      var secondary;
      var score;
      if (candidate === current) {
        continue;
      }
      candidateRect = candidate.getBoundingClientRect();
      if (horizontal) {
        primary =
          (candidateRect.left + candidateRect.right - currentRect.left - currentRect.right) *
          direction;
        secondary = Math.abs(candidateRect.top + candidateRect.bottom - currentRect.top - currentRect.bottom);
      } else {
        primary =
          (candidateRect.top + candidateRect.bottom - currentRect.top - currentRect.bottom) *
          direction;
        secondary = Math.abs(candidateRect.left + candidateRect.right - currentRect.left - currentRect.right);
      }
      if (primary <= 0) {
        continue;
      }
      score = primary + secondary * 2;
      if (score < bestScore) {
        best = candidate;
        bestScore = score;
      }
    }
    if (!best) {
      return false;
    }
    best.focus();
    return true;
  }

  if (staticOnly) {
    byId("intro-copy").textContent =
      "This static GitHub Pages build contains the interface only. Live Roblox data needs the Python backend.";
    byId("capabilities-notice").textContent = staticMessage;
  }

  byId("nav-home").onclick = function () {
    activateNav("home");
  };
  byId("nav-games").onclick = function () {
    activateNav("games");
  };
  byId("nav-search").onclick = function () {
    activateNav("search");
  };
  byId("home-browse").onclick = function () {
    activateNav("games");
  };
  byId("games-search").onclick = function () {
    activateNav("search");
  };
  byId("details-back").onclick = function () {
    if (previousScreen === "search") {
      showScreen("search");
    } else {
      showScreen("games");
    }
  };
  byId("brand").onclick = function (event) {
    event.preventDefault();
    activateNav("home");
  };
  byId("search-form").onsubmit = function (event) {
    event.preventDefault();
    runSearch(byId("search-query").value.replace(/^\s+|\s+$/g, ""));
  };
  document.onkeydown = function (event) {
    event = event || window.event;
    if ((event.key === "Escape" || event.keyCode === 27) && currentScreen === "details") {
      byId("details-back").click();
      return false;
    }
    if (
      (event.keyCode === 37 ||
        event.keyCode === 38 ||
        event.keyCode === 39 ||
        event.keyCode === 40) &&
      moveFocus(event.keyCode)
    ) {
      event.preventDefault();
      return false;
    }
    return true;
  };
}());
