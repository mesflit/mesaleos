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

// The title card's second line types itself, like a subtitle
const lines = ["Your desktop's opening scene.", 'Every setting has a window.', 'GNOME or Hyprland. Same sky.',
    'You pick every piece.'];
if (!reduced) {
    let line = 0, shown = lines[0].length, deleting = true;
    const typed = $('typed');
    const tick = () => {
        const text = lines[line];
        shown += deleting ? -1 : 1;
        typed.textContent = text.slice(0, shown);
        let wait = deleting ? 28 : 55;
        if (deleting && shown === 0) {
            deleting = false;
            line = (line + 1) % lines.length;
        } else if (!deleting && shown === lines[line].length) {
            deleting = true;
            wait = 2600;
        }
        setTimeout(tick, wait);
    };
    setTimeout(tick, 3200);
}

// Sparkles in the opening: petals by day, stars and the odd falling star by night
const canvas = $('sparkle');
const paint = canvas.getContext('2d');
let bits = [], running = !reduced, frame = 0;

function resize() {
    canvas.width = canvas.clientWidth * devicePixelRatio;
    canvas.height = canvas.clientHeight * devicePixelRatio;
    bits = Array.from({length: Math.round(canvas.width * canvas.height / 26000 / devicePixelRatio ** 2)}, () => ({
        x: Math.random() * canvas.width, y: Math.random() * canvas.height,
        s: (Math.random() * 2.4 + .6) * devicePixelRatio, a: Math.random() * Math.PI * 2,
        v: Math.random() * .6 + .3, spin: (Math.random() - .5) * .04,
    }));
}

function draw() {
    if (!running)
        return;
    frame++;
    const dark = document.body.hasAttribute('data-dark');
    const {width, height} = canvas;
    paint.clearRect(0, 0, width, height);
    for (const bit of bits) {
        if (dark) {
            const glow = .45 + .55 * Math.sin(frame * .03 * bit.v + bit.a);
            paint.fillStyle = `rgba(255, 245, 230, ${glow * .9})`;
            paint.beginPath();
            paint.arc(bit.x, bit.y, bit.s * .7, 0, Math.PI * 2);
            paint.fill();
        } else {
            bit.x += (bit.v * 1.2 + Math.sin(frame * .01 + bit.a) * .5) * devicePixelRatio;
            bit.y += bit.v * .9 * devicePixelRatio;
            bit.a += bit.spin;
            if (bit.y > height + 20 || bit.x > width + 20) {
                bit.x = Math.random() * width * .8 - width * .2;
                bit.y = -20;
            }
            paint.save();
            paint.translate(bit.x, bit.y);
            paint.rotate(bit.a);
            paint.fillStyle = 'rgba(255, 183, 207, .85)';
            paint.beginPath();
            paint.ellipse(0, 0, bit.s * 2.2, bit.s * 1.2, 0, 0, Math.PI * 2);
            paint.fill();
            paint.restore();
        }
    }
    if (dark && frame % 240 < 40) {
        const t = (frame % 240) / 40, x = width * (.15 + .5 * ((frame / 240 | 0) * .37 % 1)), y = height * .12;
        const gradient = paint.createLinearGradient(x + t * 260, y + t * 130, x + t * 260 - 160, y + t * 130 - 80);
        gradient.addColorStop(0, `rgba(255, 255, 255, ${1 - t})`);
        gradient.addColorStop(1, 'rgba(255, 255, 255, 0)');
        paint.strokeStyle = gradient;
        paint.lineWidth = 2 * devicePixelRatio;
        paint.beginPath();
        paint.moveTo(x + t * 260, y + t * 130);
        paint.lineTo(x + t * 260 - 160, y + t * 130 - 80);
        paint.stroke();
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
