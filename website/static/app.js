import {calculate} from './calculator.js';

const REPO = 'mesflit/mesaleos';
const $ = id => document.getElementById(id);

// Command bar demo: the same calculator and feature list the OS uses
const catalog = JSON.parse($('search-data').textContent);
const apps = [['Settings', 'App'], ['Mesale Center', 'App'], ['Terminal', 'App']];

function search(text) {
    const query = text.trim().toLowerCase();
    if (!query)
        return apps;
    const result = calculate(text);
    const found = catalog.filter(([name, about]) => `${name} ${about}`.toLowerCase().includes(query));
    return [...result === null ? [] : [[`= ${result}`, 'Copy']], ...found.map(([name]) => [name, 'Feature'])].slice(0, 3);
}

function showResults() {
    const rows = search($('command').value).map(([title, kind]) => {
        const row = document.createElement('li');
        const label = document.createElement('span');
        const tag = document.createElement('small');
        label.textContent = title;
        tag.textContent = kind;
        row.append(label, tag);
        return row;
    });
    $('results').replaceChildren(...rows);
}

$('command').addEventListener('input', showResults);
for (const button of document.querySelectorAll('.try')) {
    button.addEventListener('click', () => {
        $('command').value = button.textContent;
        showResults();
    });
}
showResults();

// Looks: the page wears the one picked, like the desktop does
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const looks = [...document.querySelectorAll('.look')];

function setLook(look, scroll) {
    const {dataset} = look;
    document.documentElement.style.setProperty('--hero', `url("img/${dataset.look}.webp")`);
    document.body.dataset.look = dataset.look;
    document.body.dataset.accent = dataset.accent;
    document.body.toggleAttribute('data-dark', dataset.dark === 'true');
    const name = look.querySelector('span').textContent;
    $('look-name').textContent = name;
    $('term-look').textContent = name;
    looks.forEach(other => other.setAttribute('aria-pressed', String(other === look)));
    try {
        localStorage.setItem('look', dataset.look);
    } catch {
        // Private windows: the look simply is not remembered
    }
    if (scroll)
        $('top').scrollIntoView({behavior: reduced ? 'auto' : 'smooth'});
}

function nextLook() {
    const now = looks.findIndex(look => look.getAttribute('aria-pressed') === 'true');
    setLook(looks[(now + 1) % looks.length], false);
}

for (const look of looks)
    look.addEventListener('click', () => setLook(look, true));
$('next-look').addEventListener('click', nextLook);
addEventListener('keydown', event => {
    if (event.key.toLowerCase() === 'l' && !event.ctrlKey && !event.metaKey && !event.altKey
        && !event.target.closest('input, textarea'))
        nextLook();
});
try {
    const saved = looks.find(look => look.dataset.look === localStorage.getItem('look'));
    if (saved)
        setLook(saved, false);
} catch {
    // No storage: keep the default look
}
setLook(looks.find(look => look.getAttribute('aria-pressed') === 'true') ?? looks[0], false);

// The subtitle under the title types itself, line by line
const lines = ['A desktop drawn in light.', 'Every setting has a window.', 'GNOME or Hyprland. Same sky.',
    'You choose every piece.'];
if (!reduced) {
    let line = 0, shown = lines[0].length, deleting = true;
    const typed = $('typed');
    const tick = () => {
        const text = lines[line];
        shown += deleting ? -1 : 1;
        typed.textContent = text.slice(0, shown);
        let wait = deleting ? 24 : 60;
        if (deleting && shown === 0) {
            deleting = false;
            line = (line + 1) % lines.length;
        } else if (!deleting && shown === lines[line].length) {
            deleting = true;
            wait = 2800;
        }
        setTimeout(tick, wait);
    };
    setTimeout(tick, 3400);
}

// A constellation in the opening: drifting stars, hairlines between neighbours,
// marker squares around a few. The opening is always cobalt, so they are white.
const canvas = $('sparkle');
const paint = canvas.getContext('2d');
let stars = [], running = !reduced, frame = 0;

function resize() {
    canvas.width = canvas.clientWidth * devicePixelRatio;
    canvas.height = canvas.clientHeight * devicePixelRatio;
    const count = Math.min(90, Math.round(canvas.clientWidth * canvas.clientHeight / 16000));
    stars = Array.from({length: count}, (_, i) => ({
        x: Math.random() * canvas.width, y: Math.random() * canvas.height,
        r: (Math.random() ** 3 * 3 + 1) * devicePixelRatio,
        vx: (Math.random() - .5) * .12 * devicePixelRatio, vy: (Math.random() - .5) * .08 * devicePixelRatio,
        phase: Math.random() * Math.PI * 2, marked: i % 7 === 0,
    }));
}

function draw() {
    if (!running)
        return;
    frame++;
    // The opening is always drawn in cobalt, so its stars are always light
    const ink = '255, 255, 255';
    const {width, height} = canvas;
    const reach = 150 * devicePixelRatio;
    paint.clearRect(0, 0, width, height);
    paint.lineWidth = devicePixelRatio * .6;
    for (const star of stars) {
        star.x = (star.x + star.vx + width) % width;
        star.y = (star.y + star.vy + height) % height;
    }
    for (let i = 0; i < stars.length; i++) {
        for (let j = i + 1; j < stars.length; j++) {
            const a = stars[i], b = stars[j];
            const d = Math.hypot(a.x - b.x, a.y - b.y);
            if (d < reach) {
                paint.strokeStyle = `rgba(${ink}, ${(1 - d / reach) * .35})`;
                paint.beginPath();
                paint.moveTo(a.x, a.y);
                paint.lineTo(b.x, b.y);
                paint.stroke();
            }
        }
    }
    for (const star of stars) {
        const glow = .55 + .45 * Math.sin(frame * .02 + star.phase);
        paint.fillStyle = `rgba(${ink}, ${glow})`;
        paint.shadowColor = 'rgba(185, 189, 240, .9)';
        paint.shadowBlur = star.r * 4;
        paint.beginPath();
        paint.arc(star.x, star.y, star.r, 0, Math.PI * 2);
        paint.fill();
        paint.shadowBlur = 0;
        if (star.marked) {
            const half = star.r + 7 * devicePixelRatio;
            paint.strokeStyle = `rgba(${ink}, .7)`;
            paint.strokeRect(star.x - half, star.y - half, half * 2, half * 2);
        }
    }
    requestAnimationFrame(draw);
}

if (!reduced) {
    resize();
    addEventListener('resize', resize);
    new IntersectionObserver(([entry]) => {
        const was = running;
        running = entry.isIntersecting;
        if (running && !was)
            requestAnimationFrame(draw);
    }).observe($('top'));
    requestAnimationFrame(draw);
}

// The desktop: GNOME's command bar or Hyprland's tiles
const screen = document.querySelector('.screen');
for (const tab of document.querySelectorAll('.tab')) {
    tab.addEventListener('click', () => {
        screen.dataset.session = tab.dataset.session;
        document.querySelectorAll('.tab').forEach(other => other.setAttribute('aria-selected', String(other === tab)));
    });
}
const clock = () => ($('clock').textContent = new Date().toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'}));
clock();
setInterval(clock, 30000);

// Episodes slide in as they reach the screen
const reveal = new IntersectionObserver(entries => {
    for (const entry of entries) {
        if (entry.isIntersecting) {
            entry.target.classList.add('seen');
            reveal.unobserve(entry.target);
        }
    }
}, {rootMargin: '0px 0px -10% 0px'});
for (const section of document.querySelectorAll('main > section')) {
    section.classList.add('reveal');
    reveal.observe(section);
}
// Only now may sections start hidden: if anything above failed, the page stays fully visible
document.documentElement.classList.add('js');
addEventListener('error', () => document.documentElement.classList.remove('js'));

// Screenshots
const shot = $('shot');
const tabs = document.querySelectorAll('.shot-tab');
for (const tab of tabs) {
    tab.addEventListener('click', () => {
        shot.src = `img/${tab.dataset.shot}.webp`;
        shot.alt = `${tab.textContent} of Mesale OS`;
        tabs.forEach(other => other.setAttribute('aria-pressed', String(other === tab)));
    });
}

// Feature search
$('filter').addEventListener('input', () => {
    const query = $('filter').value.trim().toLowerCase();
    let shown = 0;
    for (const group of $('picker').querySelectorAll('fieldset')) {
        let visible = 0;
        const groupMatch = group.querySelector('legend').textContent.toLowerCase().includes(query);
        for (const item of group.querySelectorAll('li')) {
            const match = !query || groupMatch || item.textContent.toLowerCase().includes(query);
            item.hidden = !match;
            visible += match;
        }
        group.hidden = !visible;
        shown += visible;
    }
    $('empty').hidden = shown > 0;
});

// Feature picker
function showCommand() {
    const boxes = [...$('picker').querySelectorAll('input')];
    const add = boxes.filter(b => b.checked && !b.defaultChecked).map(b => b.value);
    const remove = boxes.filter(b => !b.checked && b.defaultChecked).map(b => b.value);
    const parts = [];
    if (add.length)
        parts.push(`mesale-feature add ${add.join(' ')}`);
    if (remove.length)
        parts.push(`mesale-feature remove ${remove.join(' ')}`);
    $('line').textContent = parts.join(' && ') || 'Select features to get the command';
    $('copy').disabled = !parts.length;
}

$('picker').addEventListener('change', showCommand);
$('copy').addEventListener('click', async () => {
    try {
        await navigator.clipboard.writeText($('line').textContent);
        $('copy').textContent = 'Copied';
    } catch {
        getSelection().selectAllChildren($('line'));
        $('copy').textContent = 'Press Ctrl+C';
    }
    setTimeout(() => ($('copy').textContent = 'Copy command'), 1800);
});
showCommand();

// Latest build: real download link and versions
try {
    const reply = await fetch(`https://api.github.com/repos/${REPO}/releases/tags/dev`);
    if (reply.ok) {
        const release = await reply.json();
        const iso = release.assets.find(asset => asset.name.endsWith('.iso'));
        if (iso) {
            $('download').href = iso.browser_download_url;
            const date = new Date(release.published_at).toLocaleDateString('en', {dateStyle: 'medium'});
            $('release').append(` ${(iso.size / 1e9).toFixed(1)} GB, built ${date}.`);
        }
        for (const slot of document.querySelectorAll('[data-version]')) {
            const match = release.body.match(new RegExp(`^${slot.dataset.version} (\\S+)`, 'm'));
            if (match)
                slot.textContent = match[1];
        }
    }
} catch {
    // Offline or rate limited: the releases link still works
}
