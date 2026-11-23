(function () {
    "use strict";

    function cellText(td) {
        return (td.textContent || "").trim();
    }

    function parseValue(text) {
        var cleaned = text.replace(/[\s\u00a0]/g, "").replace(",", ".");
        var num = parseFloat(cleaned);
        var isNumeric = cleaned !== "" && !isNaN(num) && /^-?\d+(\.\d+)?%?$/.test(cleaned);
        return { raw: text.toLowerCase(), num: isNumeric ? num : null };
    }

    function sortTable(table, colIndex, dir) {
        var tbody = table.querySelector("tbody");
        if (!tbody) return;

        var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr"));
        var mult = dir === "asc" ? 1 : -1;

        rows.sort(function (a, b) {
            var av = parseValue(cellText(a.children[colIndex]));
            var bv = parseValue(cellText(b.children[colIndex]));

            // оба числа — сравниваем как числа
            if (av.num !== null && bv.num !== null) {
                return (av.num - bv.num) * mult;
            }
            // одно число, другое нет — нечисловое (в т.ч. null/прочерк) всегда в конец
            if (av.num !== null) return -1;
            if (bv.num !== null) return 1;
            // оба нечисловые — сравниваем как строки
            if (av.raw < bv.raw) return -1 * mult;
            if (av.raw > bv.raw) return 1 * mult;
            return 0;
        });

        rows.forEach(function (row) {
            tbody.appendChild(row);
        });
    }

    function resetIcons(table) {
        table.querySelectorAll(".js-sort-icon").forEach(function (icon) {
            icon.className = "fa-solid fa-sort ms-1 js-sort-icon";
        });
    }

    document.addEventListener("click", function (event) {
        var th = event.target.closest(".js-sortable .js-sort-col");
        if (!th) return;

        var table = th.closest("table");
        var colIndex = Array.prototype.indexOf.call(th.parentElement.children, th);
        var dir = th.dataset.sortDir === "asc" ? "desc" : "asc";

        table.querySelectorAll(".js-sort-col").forEach(function (h) {
            delete h.dataset.sortDir;
        });
        th.dataset.sortDir = dir;

        resetIcons(table);
        var icon = th.querySelector(".js-sort-icon");
        if (icon) {
            icon.className = "fa-solid " + (dir === "asc" ? "fa-sort-up" : "fa-sort-down") + " ms-1 js-sort-icon";
        }

        sortTable(table, colIndex, dir);
    });
})();
