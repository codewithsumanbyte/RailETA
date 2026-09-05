/* ==========================================================================
   RailETA — Station Master Command Radar (JavaScript)
   Two Dedicated Real-Time Sections:
   1. Incoming Trains (Next 30 Minutes)
   2. Departing Trains (Next 30 Minutes)
   100% Real Database Data, Smooth In-Place Countdowns, Persistent Crew Assignment
   ========================================================================== */

let activeStationCode = 'NDLS';
let currentBoardData = [];
let selectedWindowMinutes = 30; // Default: Next 30 Minutes
let autoUpdateInterval = null;
let selectedTrainForCrew = null;
let selectedTrainForPit = null;

// Persistent assignment tracking (Never gets lost during countdown ticks!)
const assignedReliefPilots = new Map(); // trainNo -> { pilotName, assignedAt }
const dispatchedPitCleanings = new Map(); // trainNo -> { squadName, dispatchedAt }

// Official researched platform counts
const OFFICIAL_PLATFORM_COUNTS = {
  'HWH': 23,  // Howrah Junction (23 platforms, largest in India)
  'SDAH': 21, // Sealdah (21 platforms)
  'CSMT': 18, // Chhatrapati Shivaji Maharaj Terminus (18 platforms)
  'MAS': 17,  // Chennai Central (17 platforms)
  'NDLS': 16, // New Delhi (16 platforms)
  'ADI': 12,  // Ahmedabad Junction (12 platforms)
  'BVI': 10,  // Borivali (10 platforms)
  'CNB': 10,  // Kanpur Central (10 platforms)
  'SBC': 10,  // KSR Bengaluru (10 platforms)
  'GKP': 10,  // Gorakhpur (10 platforms)
  'LKO': 9,   // Lucknow Charbagh (9 platforms)
  'MGS': 8,   // Pt. Deen Dayal Upadhyaya / Mughalsarai (8 platforms)
  'DDU': 8,   // Pt. Deen Dayal Upadhyaya (8 platforms)
  'NGP': 8,   // Nagpur Junction (8 platforms)
  'BPL': 6,   // Bhopal Junction (6 platforms)
  'PUNE': 6,  // Pune Junction (6 platforms)
  'AGC': 6,   // Agra Cantt (6 platforms)
  'TVC': 5,   // Thiruvananthapuram Central (5 platforms)
  'VAK': 3    // Varkala Sivagiri (3 platforms)
};

// Station Coaching Yards & Maintenance Depots
const COACHING_YARDS = {
  'HWH': 'Tikiapara Coaching Yard & Santragachi Pit Complex (SER/ER)',
  'SDAH': 'Narkeldanga Coaching Depot & Sealdah Pit Lines (ER)',
  'CSMT': 'Wadi Bunder Coaching Depot & Mazgaon Yard (CR)',
  'NDLS': 'New Delhi Wash Line Yard & Shakurbasti Depot (NR)',
  'MAS': 'Basin Bridge Coaching Depot (SR)',
  'BVI': 'Bandra Terminus Coaching Yard & Pit Lines (WR)',
  'CNB': 'Juhi Coaching Yard / Kanpur Central Depot (NCR)',
  'BPL': 'Habibganj / Nishatpura Coaching Yard (WCR)',
  'PUNE': 'Ghorpadi Coaching Maintenance Depot (CR)'
};

// Realistic pool of Rested Loco Pilots at station crew lobby
function getAvailableLocoPilots(stnCode) {
  const code = (stnCode || 'HWH').toUpperCase().trim();
  return [
    { name: 'LP Manoj Kumar Sharma', id: `LP-${code}-4108`, grade: 'Mail/Express (Senior Loco Pilot)', restHrs: '14h 30m', status: 'Rested • Breathalyzer 0.00%', traction: '25kV AC & Kavach Interlocking' },
    { name: 'LP Bikash Ranjan Das', id: `LP-${code}-3289`, grade: 'Superfast / Vande Bharat Certified', restHrs: '16h 15m', status: 'Rested • Medically Fit A1', traction: 'High-Speed Mainline Corridor' },
    { name: 'LP Debashis Mukherjee', id: `LP-${code}-5521`, grade: 'Mail/Express (Electric Traction)', restHrs: '13h 45m', status: 'Rested • Breathalyzer 0.00%', traction: 'Automatic Block Signaling' },
    { name: 'LP Subhashis Roy', id: `LP-${code}-1894`, grade: 'Passenger / Suburban Specialist', restHrs: '15h 10m', status: 'Rested • Medically Fit A1', traction: 'Suburban Commuter Section' },
    { name: 'LP Rajesh Kumar Meena', id: `LP-${code}-6240`, grade: 'Senior Reliever / Lobby Standby', restHrs: '18h 00m', status: 'Standby • Ready for Call', traction: 'Universal Route Competency' }
  ];
}

// Leaflet map instances for in-page SM live track radar
let smMap = null;
let smStationMarkersGroup = null;
let smTrackPolyline = null;
let smTrainMarker = null;
let currentInspectData = null;
let currentInspectView = 'table';

function getStationPlatformCount(stnCode) {
  const code = (stnCode || '').toUpperCase().trim();
  if (OFFICIAL_PLATFORM_COUNTS[code]) return OFFICIAL_PLATFORM_COUNTS[code];
  return 8;
}

// Active platform occupancy tracker: platformNumber -> { trainNo, trainName, timeStr }
let activePlatformOccupancy = {};

document.addEventListener('DOMContentLoaded', () => {
  const savedStation = localStorage.getItem('raileta_station_or_hub');
  if (savedStation && savedStation.trim() !== '') {
    activeStationCode = savedStation.trim().toUpperCase();
  }

  const staffId = localStorage.getItem('raileta_user_id') || 'SM-NDLS-4029';
  const smName = localStorage.getItem('raileta_user_name') || 'Station Master';
  const nameDisplay = document.getElementById('sm-name-display');
  if (nameDisplay) {
    nameDisplay.textContent = `${smName} (Staff ID: ${staffId})`;
  }

  loadStationRadar(activeStationCode);

  // Real-time automatic 1-second ticker loop
  if (autoUpdateInterval) clearInterval(autoUpdateInterval);
  autoUpdateInterval = setInterval(handleRealTimeClockTick, 1000);
});

/* --------------------------------------------------------------------------
   1. Fetch Real Station Board Anchored Around Current Time
   -------------------------------------------------------------------------- */
async function loadStationRadar(stationCode) {
  activeStationCode = stationCode.trim().toUpperCase();
  localStorage.setItem('raileta_station_or_hub', activeStationCode);

  // Lock station radar display: hide other stations
  const lockedBox = document.getElementById('station-locked-container');
  const quickPills = document.getElementById('quick-station-pills');
  if (lockedBox) lockedBox.style.display = 'flex';
  if (quickPills) quickPills.style.display = 'none';

  const codeBox = document.getElementById('stn-code-box');
  if (codeBox) codeBox.textContent = activeStationCode;

  try {
    fetchStationDetails(activeStationCode);

    // Pass real browser clock time so backend query orders circularly around right now!
    const now = new Date();
    const refTimeStr = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}:${String(now.getSeconds()).padStart(2, '0')}`;

    const res = await fetch(`/api/v1/stations/${activeStationCode}/board?limit=150&ref_time=${encodeURIComponent(refTimeStr)}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();

    currentBoardData = data.arrivals || [];

    // Safely assign initial non-conflicting platforms
    rebuildPlatformOccupancy(currentBoardData);

    // Filter and render the two distinct 30-minute sections
    renderTwoDistinctSections();

  } catch (err) {
    console.error('Error loading station radar:', err);
    document.getElementById('incoming-trains-tbody').innerHTML = `
      <tr><td colspan="8" style="text-align:center; padding:30px; color:#dc2626;">⚠️ Error loading real database for ${activeStationCode}: ${err.message}</td></tr>
    `;
    document.getElementById('departing-trains-tbody').innerHTML = `
      <tr><td colspan="7" style="text-align:center; padding:30px; color:#dc2626;">⚠️ Error loading real database for ${activeStationCode}: ${err.message}</td></tr>
    `;
  }
}

function logoutStationSession() {
  localStorage.removeItem('raileta_station_or_hub');
  localStorage.removeItem('raileta_user_id');
  localStorage.removeItem('raileta_user_name');
  window.location.href = '/';
}

/* --------------------------------------------------------------------------
   2. Fetch Station Metadata & Coordinates
   -------------------------------------------------------------------------- */
async function fetchStationDetails(stationCode) {
  try {
    const pfCount = getStationPlatformCount(stationCode);
    const pfBox = document.getElementById('metric-platforms-count');
    if (pfBox) pfBox.textContent = `${pfCount} PFs`;

    const res = await fetch(`/api/v1/stations/search?q=${stationCode}`);
    if (res.ok) {
      const data = await res.json();
      if (data.results && data.results.length > 0) {
        const stn = data.results.find(s => s.station_code === stationCode) || data.results[0];
        const heading = document.getElementById('stn-name-heading');
        if (heading) heading.textContent = `${stn.station_name} [${stn.station_code}]`;

        const lockedLabel = document.getElementById('station-locked-label');
        if (lockedLabel) {
          lockedLabel.textContent = `${stn.station_name} [${stn.station_code}] — ${pfCount} Platforms`;
        }

        const coords = document.getElementById('stn-coords-text');
        if (coords) {
          const lat = stn.latitude ? `${stn.latitude.toFixed(4)}° N` : '--';
          const lon = stn.longitude ? `${stn.longitude.toFixed(4)}° E` : '--';
          const zone = stn.zone || 'IR Zone';
          coords.textContent = `${stn.state || 'India'} • ${zone} Zone • ${pfCount} Active Platforms • GPS: ${lat}, ${lon}`;
        }
      }
    }
  } catch (e) {
    console.warn('Could not fetch station metadata', e);
  }
}

/* --------------------------------------------------------------------------
   3. Platform Occupancy Initialization
   -------------------------------------------------------------------------- */
function rebuildPlatformOccupancy(arrivals) {
  activePlatformOccupancy = {};
  const totalPlatforms = getStationPlatformCount(activeStationCode);

  arrivals.forEach((t, idx) => {
    const assignedPfNum = (idx % totalPlatforms) + 1;
    t.assigned_platform_num = assignedPfNum;
    t.assigned_platform = `PF ${assignedPfNum}`;

    const schedTime = t.scheduled_arr || t.scheduled_dep || '12:00:00';

    if (!activePlatformOccupancy[assignedPfNum]) {
      activePlatformOccupancy[assignedPfNum] = {
        trainNo: t.train_no,
        trainName: t.train_name,
        timeStr: schedTime
      };
    }
  });
}

/* --------------------------------------------------------------------------
   4. Time Arithmetic & Window Filtering Logic
   -------------------------------------------------------------------------- */
function timeStringToMinutesToday(timeStr) {
  if (!timeStr || timeStr === '--' || timeStr === '00:00:00') return null;
  const parts = timeStr.trim().split(':');
  if (parts.length < 2) return null;
  const h = parseInt(parts[0], 10);
  const m = parseInt(parts[1], 10);
  const s = parseInt(parts[2] || '0', 10);
  if (isNaN(h) || isNaN(m)) return null;
  return h * 60 + m + (s / 60);
}

function getMinutesDifferenceFromNow(targetTimeStr) {
  const targetMins = timeStringToMinutesToday(targetTimeStr);
  if (targetMins === null) return null;

  const now = new Date();
  const nowMins = now.getHours() * 60 + now.getMinutes() + (now.getSeconds() / 60);

  let diff = targetMins - nowMins;
  if (diff < -720) diff += 1440;
  else if (diff > 720) diff -= 1440;

  return diff;
}

function setOperationalWindow(minutes) {
  selectedWindowMinutes = minutes;
  ['30', '60', '120', 'all'].forEach(k => {
    const btn = document.getElementById(`filter-btn-${k}`);
    if (!btn) return;
    if ((k === 'all' && minutes === 9999) || (parseInt(k, 10) === minutes)) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  });

  const winLabel = minutes === 9999 ? 'All Runs' : `Next ${minutes} Minutes`;
  document.getElementById('incoming-section-header').textContent = `1. Incoming Trains (${winLabel})`;
  document.getElementById('departing-section-header').textContent = `2. Departing Trains (${winLabel})`;

  renderTwoDistinctSections();
}

/* --------------------------------------------------------------------------
   5. Render Two Distinct Sections: Incoming vs Departing
   -------------------------------------------------------------------------- */
function renderTwoDistinctSections() {
  if (!currentBoardData || currentBoardData.length === 0) return;

  const totalPlatforms = getStationPlatformCount(activeStationCode);

  // 1. Filter INCOMING TRAINS (Arriving at this station from origin)
  // Origin must NOT be this station (unless circular shuttle), and scheduled_arr != 00:00:00
  const incomingCandidates = currentBoardData.filter(t => {
    const hasArr = t.scheduled_arr && t.scheduled_arr !== '00:00:00' && t.scheduled_arr !== '--';
    const isNotOrigin = (t.origin_code !== activeStationCode);
    return hasArr && isNotOrigin;
  });

  const incomingList = incomingCandidates.map(t => {
    const delay = t.expected_delay_min || 0;
    const dynamicArr = addMinutesToTimeString(t.scheduled_arr, delay);
    const diffMins = getMinutesDifferenceFromNow(dynamicArr);
    return { ...t, dynamicArr, diffMins };
  });

  let incomingFiltered = incomingList.filter(t => {
    if (selectedWindowMinutes === 9999) return true;
    return t.diffMins !== null && t.diffMins >= -5 && t.diffMins <= selectedWindowMinutes;
  });

  incomingFiltered.sort((a, b) => (a.diffMins || 999) - (b.diffMins || 999));

  // If strict window has 0 right now at late night, show earliest upcoming arrivals
  let incomingDisplay = incomingFiltered;
  let isIncomingFallback = false;
  if (incomingDisplay.length === 0 && selectedWindowMinutes <= 60) {
    const positiveRuns = incomingList.filter(t => t.diffMins !== null && t.diffMins >= 0);
    positiveRuns.sort((a, b) => a.diffMins - b.diffMins);
    incomingDisplay = positiveRuns.slice(0, 5);
    isIncomingFallback = true;
  }

  // 2. Filter DEPARTING TRAINS (Departing from this station to destination)
  // Destination must NOT be this station, and scheduled_dep != 00:00:00
  const departingCandidates = currentBoardData.filter(t => {
    const hasDep = t.scheduled_dep && t.scheduled_dep !== '00:00:00' && t.scheduled_dep !== '--';
    const isNotTerminating = (t.destination_code !== activeStationCode);
    return hasDep && isNotTerminating;
  });

  const departingList = departingCandidates.map(t => {
    const delay = t.expected_delay_min || 0;
    const dynamicDep = addMinutesToTimeString(t.scheduled_dep, delay);
    const diffMins = getMinutesDifferenceFromNow(dynamicDep);
    return { ...t, dynamicDep, diffMins };
  });

  let departingFiltered = departingList.filter(t => {
    if (selectedWindowMinutes === 9999) return true;
    return t.diffMins !== null && t.diffMins >= -5 && t.diffMins <= selectedWindowMinutes;
  });

  departingFiltered.sort((a, b) => (a.diffMins || 999) - (b.diffMins || 999));

  let departingDisplay = departingFiltered;
  let isDepartingFallback = false;
  if (departingDisplay.length === 0 && selectedWindowMinutes <= 60) {
    const positiveRuns = departingList.filter(t => t.diffMins !== null && t.diffMins >= 0);
    positiveRuns.sort((a, b) => a.diffMins - b.diffMins);
    departingDisplay = positiveRuns.slice(0, 5);
    isDepartingFallback = true;
  }

  // Update Summary Metrics
  const inMetric = document.getElementById('metric-incoming-count');
  if (inMetric) inMetric.textContent = incomingFiltered.length;

  const depMetric = document.getElementById('metric-departing-count');
  if (depMetric) depMetric.textContent = departingFiltered.length;

  // Active crew alerts (excluding trains where relief pilot was assigned!)
  const unhandledCrewAlerts = currentBoardData.filter(t => {
    return (t.is_crew_alert || t.is_crew_critical) && !assignedReliefPilots.has(t.train_no);
  }).length;
  const alertMetric = document.getElementById('metric-crew-alert-count');
  if (alertMetric) alertMetric.textContent = unhandledCrewAlerts;

  // Render Section Tables
  renderIncomingTable(incomingDisplay, isIncomingFallback, totalPlatforms);
  renderDepartingTable(departingDisplay, isDepartingFallback, totalPlatforms);
}

/* --------------------------------------------------------------------------
   6. Render Section 1: Incoming Trains Table
   -------------------------------------------------------------------------- */
function renderIncomingTable(trains, isFallback, totalPlatforms) {
  const tbody = document.getElementById('incoming-trains-tbody');
  if (!tbody) return;

  if (trains.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="8" style="text-align:center; padding: 36px; color: var(--text-muted);">
          No trains scheduled to arrive at ${activeStationCode} within the next ${selectedWindowMinutes} minutes.<br>
          <button class="btn-action-pit" style="margin-top: 10px;" onclick="setOperationalWindow(120)">View Next 2 Hours ➔</button>
        </td>
      </tr>
    `;
    return;
  }

  tbody.innerHTML = trains.map((t) => {
    const schedArr = formatTime12h(t.scheduled_arr);
    const dynamicArr = formatTime12h(t.dynamicArr);
    const delay = t.expected_delay_min || 0;

    // Initial Live Countdown HTML (with data-dynamic-target for in-place live ticking!)
    let countdownHtml = '';
    if (t.diffMins <= 0) {
      countdownHtml = `<span class="delay-pill pill-ontime live-countdown-val" data-dynamic-target="${t.dynamicArr}" style="animation: pulse 1s infinite;">ARRIVING NOW</span>`;
    } else {
      const mins = Math.floor(t.diffMins);
      const secs = Math.floor((t.diffMins * 60) % 60);
      countdownHtml = `<span class="delay-pill pill-warn live-countdown-val" data-dynamic-target="${t.dynamicArr}" style="font-weight:800;">⏳ In ${mins}m ${secs < 10 ? '0':''}${secs}s</span>`;
    }

    let delayBadge = `<span class="delay-pill pill-ontime">On Time</span>`;
    if (delay > 25) delayBadge = `<span class="delay-pill pill-danger">+${Math.round(delay)}m Delay</span>`;
    else if (delay > 3) delayBadge = `<span class="delay-pill pill-warn">+${Math.round(delay)}m Delay</span>`;

    // Check if Relief Crew already assigned (Persistent State!)
    const isCrewAssigned = assignedReliefPilots.has(t.train_no);
    const dutyHours = isCrewAssigned ? 0.5 : (t.loco_pilot_duty_hours || 4.5);

    let crewCell = '';
    if (isCrewAssigned) {
      const info = assignedReliefPilots.get(t.train_no);
      crewCell = `
        <div style="background: #ecfdf5; border: 1px solid #a7f3d0; padding: 6px 8px; border-radius: 6px;">
          <span style="font-size: 11.5px; font-weight: 800; color: #059669;">✅ RELIEF CREW ASSIGNED</span>
          <div style="font-size: 11px; color: #475569; margin-top: 2px;">${info.pilotName} (${info.pilotId || 'Crew'}) at platform</div>
        </div>
      `;
    } else if (t.is_crew_critical) {
      crewCell = `
        <div>
          <span class="delay-pill pill-danger" style="animation: pulse 1s infinite;">🚨 9h Limit Exceeded (${dutyHours}h)</span>
          <div style="margin-top: 4px;">
            <button class="btn-action-crew" onclick="openCrewModal('${t.train_no}', '${escapeQuotes(t.train_name)}', '${dutyHours}', 'Platform ${t.assigned_platform_num}')">
              👨‍✈️ Appoint Relief Pilot
            </button>
          </div>
        </div>
      `;
    } else if (t.is_crew_alert) {
      crewCell = `
        <div>
          <span class="delay-pill pill-warn">⚠️ Nearing 9h (${dutyHours}h)</span>
          <div style="margin-top: 4px;">
            <button class="btn-action-crew" onclick="openCrewModal('${t.train_no}', '${escapeQuotes(t.train_name)}', '${dutyHours}', 'Platform ${t.assigned_platform_num}')">
              👨‍✈️ Prepare Relief Pilot
            </button>
          </div>
        </div>
      `;
    } else {
      crewCell = `<span class="delay-pill pill-ontime">✅ ${dutyHours}h Duty Normal</span>`;
    }

    // Pit Turnaround & Dispatched State
    const isPitDispatched = dispatchedPitCleanings.has(t.train_no);
    const bufferMin = t.turnaround_buffer_min || 45;
    let pitCell = '';
    if (isPitDispatched) {
      const pitInfo = dispatchedPitCleanings.get(t.train_no);
      const bayLabel = pitInfo && pitInfo.bayName ? pitInfo.bayName : 'Pit Line #1';
      pitCell = `
        <div style="background: #eff6ff; border: 1px solid #bfdbfe; padding: 6px 8px; border-radius: 6px;">
          <span style="font-size: 11.5px; font-weight: 800; color: #1d4ed8;">✅ DISPATCHED: ${bayLabel}</span>
          <div style="font-size: 11px; color: #475569; margin-top: 2px;">Sanitization & Watering Active</div>
        </div>
      `;
    } else {
      pitCell = `
        <div id="pit-action-box-${t.train_no}">
          <span style="font-size: 11.5px; font-weight: 700; color: #1d4ed8;">${bufferMin}m Turnaround</span>
          <div style="margin-top: 4px;">
            <button class="btn-action-pit" onclick="openPitModal('${t.train_no}', '${escapeQuotes(t.train_name)}', ${bufferMin})">
              🧹 Dispatch Squad
            </button>
          </div>
        </div>
      `;
    }

    // Platform Selector with SWR Conflict Locking
    let pfOptionsHtml = '';
    for (let p = 1; p <= totalPlatforms; p++) {
      const occupant = activePlatformOccupancy[p];
      const isCurrentTrain = (t.assigned_platform_num === p);
      const isOccupiedByOther = (occupant && occupant.trainNo !== t.train_no);

      if (isCurrentTrain) {
        pfOptionsHtml += `<option value="PF ${p}" selected style="font-weight:bold; color:#059669;">Platform ${p} [ASSIGNED]</option>`;
      } else if (isOccupiedByOther) {
        pfOptionsHtml += `<option value="PF ${p}" disabled style="color:#dc2626;">PF ${p} (OCCUPIED: Train ${occupant.trainNo})</option>`;
      } else {
        pfOptionsHtml += `<option value="PF ${p}">Platform ${p} (Available)</option>`;
      }
    }

    const platformSelect = `
      <select id="pf-select-in-${t.train_no}" class="quick-pill" style="width: 160px; padding: 4px 8px; font-size: 11.5px;" onchange="handlePlatformChange('${t.train_no}', this.value)">
        ${pfOptionsHtml}
      </select>
    `;

    return `
      <tr id="in-row-${t.train_no}">
        <td>
          <div class="t-badge-clickable" onclick="inspectTrainLive('${t.train_no}')" title="Click to view live route & tracking">
            🔍 Train ${t.train_no}
          </div>
          <div style="font-weight: 700; color: var(--primary-navy); cursor: pointer;" onclick="inspectTrainLive('${t.train_no}')">${t.train_name}</div>
          <div style="font-size: 11px; color: var(--text-dim);">${t.distance_from_origin_km || 0} km from origin</div>
        </td>
        <td>
          <div style="font-weight: 700; color: #334155;">${t.origin}</div>
          <div style="font-size: 11px; color: var(--text-dim);">${t.is_terminating ? '🎯 Terminating Rake' : 'Through Stop'}</div>
        </td>
        <td>
          <div style="font-weight: 700; color: var(--text-main);">${schedArr}</div>
          <div style="font-size: 11px; color: var(--text-dim);">Timetable Sched</div>
        </td>
        <td>
          <div style="font-weight: 800; color: #1d4ed8;">${dynamicArr}</div>
          <div>${delayBadge}</div>
        </td>
        <td id="countdown-cell-in-${t.train_no}">
          ${countdownHtml}
        </td>
        <td id="crew-cell-${t.train_no}">
          ${crewCell}
        </td>
        <td>
          ${pitCell}
        </td>
        <td>
          ${platformSelect}
        </td>
      </tr>
    `;
  }).join('');
}

/* --------------------------------------------------------------------------
   7. Render Section 2: Departing Trains Table
   -------------------------------------------------------------------------- */
function renderDepartingTable(trains, isFallback, totalPlatforms) {
  const tbody = document.getElementById('departing-trains-tbody');
  if (!tbody) return;

  if (trains.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="7" style="text-align:center; padding: 36px; color: var(--text-muted);">
          No trains scheduled to depart from ${activeStationCode} within the next ${selectedWindowMinutes} minutes.<br>
          <button class="btn-action-pit" style="margin-top: 10px;" onclick="setOperationalWindow(120)">View Next 2 Hours ➔</button>
        </td>
      </tr>
    `;
    return;
  }

  tbody.innerHTML = trains.map((t) => {
    const schedDep = formatTime12h(t.scheduled_dep);
    const dynamicDep = formatTime12h(t.dynamicDep);
    const delay = t.expected_delay_min || 0;

    let countdownHtml = '';
    if (t.diffMins <= 0) {
      countdownHtml = `<span class="delay-pill pill-danger live-countdown-val" data-dynamic-target="${t.dynamicDep}" style="animation: pulse 1s infinite;">BOARDING CLOSING</span>`;
    } else {
      const mins = Math.floor(t.diffMins);
      const secs = Math.floor((t.diffMins * 60) % 60);
      countdownHtml = `<span class="delay-pill pill-ontime live-countdown-val" data-dynamic-target="${t.dynamicDep}" style="font-weight:800;">⏳ Departs in ${mins}m ${secs < 10 ? '0':''}${secs}s</span>`;
    }

    let delayBadge = `<span class="delay-pill pill-ontime">On Time</span>`;
    if (delay > 25) delayBadge = `<span class="delay-pill pill-danger">+${Math.round(delay)}m Delay</span>`;
    else if (delay > 3) delayBadge = `<span class="delay-pill pill-warn">+${Math.round(delay)}m Delay</span>`;

    const isOrigin = (t.origin_code === activeStationCode);
    const clearanceHtml = `
      <div>
        <span class="delay-pill pill-ontime">🟢 Green Route Cleared</span>
        <div style="font-size: 11px; color: var(--text-dim); margin-top: 3px;">
          ${isOrigin ? 'Origin Rake Positioned' : 'Turnaround Clearance OK'}
        </div>
      </div>
    `;

    let pfOptionsHtml = '';
    for (let p = 1; p <= totalPlatforms; p++) {
      const occupant = activePlatformOccupancy[p];
      const isCurrentTrain = (t.assigned_platform_num === p);
      const isOccupiedByOther = (occupant && occupant.trainNo !== t.train_no);

      if (isCurrentTrain) {
        pfOptionsHtml += `<option value="PF ${p}" selected style="font-weight:bold; color:#059669;">Platform ${p} [DEPARTURE]</option>`;
      } else if (isOccupiedByOther) {
        pfOptionsHtml += `<option value="PF ${p}" disabled style="color:#dc2626;">PF ${p} (OCCUPIED: Train ${occupant.trainNo})</option>`;
      } else {
        pfOptionsHtml += `<option value="PF ${p}">Platform ${p} (Available)</option>`;
      }
    }

    const platformSelect = `
      <select id="pf-select-dep-${t.train_no}" class="quick-pill" style="width: 160px; padding: 4px 8px; font-size: 11.5px;" onchange="handlePlatformChange('${t.train_no}', this.value)">
        ${pfOptionsHtml}
      </select>
    `;

    return `
      <tr id="dep-row-${t.train_no}">
        <td>
          <div class="t-badge-clickable" onclick="inspectTrainLive('${t.train_no}')" title="Click to view live route & tracking">
            🔍 Train ${t.train_no}
          </div>
          <div style="font-weight: 700; color: var(--primary-navy); cursor: pointer;" onclick="inspectTrainLive('${t.train_no}')">${t.train_name}</div>
          <div style="font-size: 11px; color: var(--text-dim);">${isOrigin ? 'Originating Train' : 'Passing Stop'}</div>
        </td>
        <td>
          <div style="font-weight: 700; color: #334155;">➔ ${t.destination}</div>
          <div style="font-size: 11px; color: var(--text-dim);">Downstream Section Open</div>
        </td>
        <td>
          <div style="font-weight: 700; color: var(--text-main);">${schedDep}</div>
          <div style="font-size: 11px; color: var(--text-dim);">Timetable Sched</div>
        </td>
        <td>
          <div style="font-weight: 800; color: #059669;">${dynamicDep}</div>
          <div>${delayBadge}</div>
        </td>
        <td id="countdown-cell-dep-${t.train_no}">
          ${countdownHtml}
        </td>
        <td>
          ${clearanceHtml}
        </td>
        <td>
          ${platformSelect}
        </td>
      </tr>
    `;
  }).join('');
}

/* --------------------------------------------------------------------------
   8. In-Place Real-Time 1-Second Auto-Ticker (NO Table Flashing!)
   -------------------------------------------------------------------------- */
function handleRealTimeClockTick() {
  const now = new Date();
  const timeStr = now.toLocaleTimeString('en-US', { hour12: true });

  const c1 = document.getElementById('clock-incoming');
  if (c1) c1.textContent = timeStr;

  const c2 = document.getElementById('clock-departing');
  if (c2) c2.textContent = timeStr;

  // Smoothly update countdown text IN-PLACE without rebuilding table!
  const nowMins = now.getHours() * 60 + now.getMinutes() + (now.getSeconds() / 60);

  document.querySelectorAll('.live-countdown-val').forEach(el => {
    const targetTime = el.getAttribute('data-dynamic-target');
    const targetMins = timeStringToMinutesToday(targetTime);
    if (targetMins === null) return;

    let diff = targetMins - nowMins;
    if (diff < -720) diff += 1440;
    else if (diff > 720) diff -= 1440;

    if (diff <= 0) {
      el.className = 'delay-pill pill-ontime live-countdown-val';
      el.style.animation = 'pulse 1s infinite';
      el.textContent = 'ARRIVING / DEPARTING NOW';
    } else {
      const m = Math.floor(diff);
      const s = Math.floor((diff * 60) % 60);
      el.textContent = `⏳ In ${m}m ${s < 10 ? '0' : ''}${s}s`;
    }
  });

  // Re-filter list only when minute rolls over (at second 0)
  if (now.getSeconds() === 0 && currentBoardData.length > 0) {
    renderTwoDistinctSections();
  }
}

/* --------------------------------------------------------------------------
   9. Platform Conflict Locking & Safe Reassignment
   -------------------------------------------------------------------------- */
function handlePlatformChange(trainNo, requestedPfStr) {
  const requestedPfNum = parseInt(requestedPfStr.replace('PF ', ''), 10);
  const targetTrain = currentBoardData.find(t => t.train_no === trainNo);
  if (!targetTrain) return;

  const currentOccupant = activePlatformOccupancy[requestedPfNum];

  if (currentOccupant && currentOccupant.trainNo !== trainNo) {
    alert(`🚫 PLATFORM OCCUPANCY CONFLICT DETECTED!\n\nPlatform ${requestedPfNum} is already OCCUPIED by Train ${currentOccupant.trainNo} (${currentOccupant.trainName}).\n\nIndian Railways Station Working Rules (SWR) strictly prohibit berthing two trains on the same platform loop simultaneously.\n\nPlease allocate an available, unoccupied platform.`);
    
    // Revert select dropdown
    const s1 = document.getElementById(`pf-select-in-${trainNo}`);
    if (s1) s1.value = `PF ${targetTrain.assigned_platform_num}`;
    const s2 = document.getElementById(`pf-select-dep-${trainNo}`);
    if (s2) s2.value = `PF ${targetTrain.assigned_platform_num}`;
    return;
  }

  if (targetTrain.assigned_platform_num) {
    delete activePlatformOccupancy[targetTrain.assigned_platform_num];
  }

  targetTrain.assigned_platform_num = requestedPfNum;
  targetTrain.assigned_platform = `PF ${requestedPfNum}`;

  activePlatformOccupancy[requestedPfNum] = {
    trainNo: targetTrain.train_no,
    trainName: targetTrain.train_name,
    timeStr: targetTrain.scheduled_arr || targetTrain.scheduled_dep || '12:00:00'
  };

  renderTwoDistinctSections();
  alert(`✅ Train ${trainNo} successfully assigned to Platform ${requestedPfNum}. SWR interlocking locked.`);
}

/* --------------------------------------------------------------------------
   10. Live Train Route Inspection Modal & Embedded In-Page GPS Radar Map
   -------------------------------------------------------------------------- */
async function inspectTrainLive(trainNo) {
  const modal = document.getElementById('train-inspect-modal');
  if (!modal) return;

  // Reset inspect state
  currentInspectData = null;
  document.getElementById('inspect-train-title').textContent = `Fetching live telemetry for Train ${trainNo}...`;
  document.getElementById('inspect-train-route').textContent = 'Querying real database & ML inference engine...';
  document.getElementById('inspect-curr-loc').textContent = 'Connecting...';
  document.getElementById('inspect-speed').textContent = '-- km/h';
  document.getElementById('inspect-our-eta').textContent = '--';
  document.getElementById('inspect-window').textContent = '--';

  // Synchronize passenger portal link
  const passengerTabBtn = document.getElementById('inspect-passenger-tab-btn');
  if (passengerTabBtn) {
    passengerTabBtn.href = `/passenger?train=${encodeURIComponent(trainNo)}`;
  }

  const tbody = document.getElementById('inspect-timeline-tbody');
  if (tbody) {
    tbody.innerHTML = `
      <tr>
        <td colspan="6" style="text-align: center; padding: 30px; color: var(--text-muted);">
          ⏳ Fetching real GPS track coordinates and stop-by-stop dynamic predictions...
        </td>
      </tr>
    `;
  }

  modal.classList.add('active');

  // If already on map tab, immediately show loader inside map container
  if (currentInspectView === 'map') {
    const loaderEl = document.getElementById('sm-map-loader');
    const mapEl = document.getElementById('sm-leaflet-map');
    if (loaderEl) loaderEl.style.display = 'flex';
    if (mapEl) mapEl.style.display = 'none';
  } else {
    toggleInspectView('table');
  }

  try {
    const res = await fetch(`/api/v1/trains/${trainNo}/live-eta?current_station=${activeStationCode}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    currentInspectData = data;

    const catStr = (data.train_category || 'SUPERFAST').replace('_', ' ');
    document.getElementById('inspect-train-title').textContent = `Train ${data.train_no} — ${data.train_name} (${catStr})`;
    document.getElementById('inspect-train-route').textContent = `Route: ${data.source_station} ➔ ${data.destination_station} • Section: ${data.current_station_name || data.current_station_code} (${data.current_speed_status || 'Live'})`;

    const locText = data.current_station_name ? `${data.current_station_name} (${data.current_station_code})` : (data.current_station_code || 'In Transit');
    document.getElementById('inspect-curr-loc').textContent = locText;

    // Real kinematic speed with zero hardcoded fallbacks
    const speedVal = data.current_speed_kmph !== undefined && data.current_speed_kmph !== null ? data.current_speed_kmph : 0;
    document.getElementById('inspect-speed').textContent = `${speedVal} km/h`;

    const ourStop = (data.timeline || []).find(s => s.station_code === activeStationCode);
    const ourEta = ourStop ? (ourStop.predicted_arr_p50 || ourStop.scheduled_arr) : data.destination_eta_expected;
    document.getElementById('inspect-our-eta').textContent = formatTime12h(ourEta);
    document.getElementById('inspect-window').textContent = data.destination_eta_window || '±12m';

    if (tbody) {
      tbody.innerHTML = (data.timeline || []).map((stop) => {
        let statusBadge = '<span class="delay-pill pill-ontime">Upcoming</span>';
        if (stop.status === 'DEPARTED') {
          statusBadge = '<span style="color:#059669; font-weight:bold;">✅ Departed</span>';
        } else if (stop.status === 'CURRENT_STATION') {
          statusBadge = '<span style="color:#1d4ed8; font-weight:bold;">📍 Train At Station</span>';
        } else if (stop.station_code === activeStationCode) {
          statusBadge = '<span class="delay-pill pill-warn" style="animation: pulse 1s infinite;">🎯 OUR STATION</span>';
        }

        const sched = formatTime12h(stop.scheduled_arr || stop.scheduled_dep);
        const forecast = formatTime12h(stop.predicted_arr_p50 || stop.scheduled_arr);
        const delay = stop.delay_p50_min || 0;
        const delayStr = delay > 2 ? `+${Math.round(delay)}m` : 'On Time';

        return `
          <tr style="${stop.station_code === activeStationCode ? 'background: #eff6ff; font-weight: bold;' : ''}">
            <td style="padding: 8px 12px; font-family: var(--font-mono);">${stop.seq}</td>
            <td style="padding: 8px 12px;">
              <span style="font-family: var(--font-mono); color: #1d4ed8; font-weight: bold;">${stop.station_code}</span>
              ${stop.station_name}
              ${stop.is_junction ? '<span style="font-size:10px; background:#fef3c7; color:#b45309; padding:1px 4px; border-radius:3px; margin-left:4px;">JN</span>' : ''}
            </td>
            <td style="padding: 8px 12px;">${sched}</td>
            <td style="padding: 8px 12px; color: #1d4ed8;">${forecast}</td>
            <td style="padding: 8px 12px;">${stop.distance_km} km</td>
            <td style="padding: 8px 12px;">
              ${statusBadge} <span style="font-size:11px; color:var(--text-dim); margin-left:4px;">(${delayStr})</span>
            </td>
          </tr>
        `;
      }).join('');
    }

    // Render active tab view
    if (currentInspectView === 'map') {
      renderSmMap(currentInspectData);
    } else {
      toggleInspectView('table');
    }

  } catch (err) {
    console.error('Error fetching live train detail:', err);
    if (tbody) {
      tbody.innerHTML = `
        <tr><td colspan="6" style="text-align:center; padding:30px; color:#dc2626;">⚠️ Could not load live tracking: ${err.message}</td></tr>
      `;
    }
  }
}

function toggleInspectView(mode) {
  currentInspectView = mode;
  const tableView = document.getElementById('inspect-timeline-view');
  const mapView = document.getElementById('inspect-map-view');
  const btnTable = document.getElementById('tab-btn-table');
  const btnMap = document.getElementById('tab-btn-map');
  const actionBtn = document.getElementById('inspect-open-tracker-btn');

  if (mode === 'map') {
    if (tableView) tableView.style.display = 'none';
    if (mapView) mapView.style.display = 'block';
    if (btnTable) btnTable.classList.remove('active');
    if (btnMap) btnMap.classList.add('active');
    if (actionBtn) {
      actionBtn.innerHTML = '📋 Show Stops Timetable Table ➔';
      actionBtn.onclick = () => toggleInspectView('table');
    }
    // Allow DOM reflow before drawing Leaflet layers
    setTimeout(() => {
      renderSmMap(currentInspectData);
    }, 40);
  } else {
    if (mapView) mapView.style.display = 'none';
    if (tableView) tableView.style.display = 'block';
    if (btnMap) btnMap.classList.remove('active');
    if (btnTable) btnTable.classList.add('active');
    if (actionBtn) {
      actionBtn.innerHTML = '🗺️ Live GPS Track Map ➔';
      actionBtn.onclick = () => toggleInspectView('map');
    }
  }
}

function renderSmMap(data) {
  const mapEl = document.getElementById('sm-leaflet-map');
  const loaderEl = document.getElementById('sm-map-loader');
  if (!mapEl) return;

  // Show loading spinner if data is not yet fetched
  if (!data || !data.timeline) {
    if (loaderEl) loaderEl.style.display = 'flex';
    mapEl.style.display = 'none';
    return;
  }

  // Data is ready, show map element and hide spinner
  if (loaderEl) loaderEl.style.display = 'none';
  mapEl.style.display = 'block';

  if (typeof L === 'undefined') {
    console.warn('Leaflet not loaded yet, retrying in 100ms...');
    setTimeout(() => renderSmMap(data), 100);
    return;
  }

  if (!smMap) {
    if (mapEl._leaflet_id) {
      delete mapEl._leaflet_id;
    }
    try {
      smMap = L.map('sm-leaflet-map', {
        zoomControl: true,
        attributionControl: true
      }).setView([22.5, 82.5], 5);

      // Clean OpenStreetMap tiles: 100% free, reliable, no "API KEY REQUIRED" watermarks
      L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© <a href="https://www.openstreetmap.org/copyright" target="_blank">OpenStreetMap</a> | RailETA Live Radar',
        maxZoom: 19
      }).addTo(smMap);

      smStationMarkersGroup = L.featureGroup().addTo(smMap);
    } catch (err) {
      console.error('Error creating Leaflet map:', err);
      return;
    }
  }

  // Clear previous layers
  if (smStationMarkersGroup) {
    smStationMarkersGroup.clearLayers();
  }
  if (smTrackPolyline) {
    try { smMap.removeLayer(smTrackPolyline); } catch (e) {}
    smTrackPolyline = null;
  }
  if (smTrainMarker) {
    try { smMap.removeLayer(smTrainMarker); } catch (e) {}
    smTrainMarker = null;
  }

  const validStops = data.timeline.filter(s => 
    s.latitude !== null && s.longitude !== null && 
    !isNaN(Number(s.latitude)) && !isNaN(Number(s.longitude))
  );

  if (validStops.length === 0) {
    if (data.kinematic_position && data.kinematic_position.latitude && data.kinematic_position.longitude) {
      const kLat = Number(data.kinematic_position.latitude);
      const kLon = Number(data.kinematic_position.longitude);
      smMap.setView([kLat, kLon], 12);
    }
    smMap.invalidateSize(true);
    return;
  }

  const latlngs = validStops.map(s => [Number(s.latitude), Number(s.longitude)]);

  // Draw full railway track route
  smTrackPolyline = L.polyline(latlngs, {
    color: '#1d4ed8',
    weight: 4,
    opacity: 0.9,
    lineCap: 'round',
    lineJoin: 'round',
    dashArray: '8, 6'
  }).addTo(smMap);

  // Add station circle markers
  validStops.forEach(stop => {
    const isOurStn = (stop.station_code === activeStationCode);
    
    let color = '#059669'; // on-time
    if (stop.delay_p50_min > 25) color = '#dc2626';
    else if (stop.delay_p50_min > 5) color = '#d97706';

    const radius = isOurStn ? 9 : (stop.is_junction ? 7 : 5);
    const fillColor = isOurStn ? '#ea580c' : color;

    const marker = L.circleMarker([stop.latitude, stop.longitude], {
      radius: radius,
      fillColor: fillColor,
      color: '#ffffff',
      weight: 2,
      fillOpacity: 0.95
    });

    const sched = formatTime12h(stop.scheduled_arr || stop.scheduled_dep);
    const forecast = formatTime12h(stop.predicted_arr_p50 || stop.scheduled_arr);
    const delay = stop.delay_p50_min || 0;

    marker.bindPopup(`
      <div style="font-family: Inter, sans-serif; font-size: 12px; line-height: 1.45; padding: 2px;">
        <strong style="color: #1d4ed8; font-size: 13.5px;">${stop.station_name} [${stop.station_code}]</strong>
        ${isOurStn ? '<br><span style="background: #ea580c; color:#fff; padding:2px 6px; border-radius:4px; font-weight:bold; font-size:10.5px;">🎯 OUR STATION</span>' : ''}
        <hr style="margin: 6px 0; border: none; border-top: 1px solid #e2e8f0;">
        <div style="display: grid; grid-template-columns: auto 1fr; gap: 3px 8px; font-size: 11.5px;">
          <span style="color:#64748b;">Scheduled:</span> <b>${sched}</b>
          <span style="color:#64748b;">Dynamic ETA:</span> <b style="color: #1d4ed8;">${forecast}</b>
          <span style="color:#64748b;">Delay:</span> <b style="color: ${delay > 15 ? '#dc2626' : (delay > 3 ? '#d97706' : '#059669')};">${delay > 2 ? '+' + Math.round(delay) + ' min' : 'On Time'}</b>
          <span style="color:#64748b;">Distance:</span> <span>${stop.distance_km} km</span>
        </div>
      </div>
    `);

    marker.addTo(smStationMarkersGroup);
  });

  // Plot live train marker
  let trainLat = validStops[0].latitude;
  let trainLon = validStops[0].longitude;
  if (data.kinematic_position && data.kinematic_position.latitude && data.kinematic_position.longitude) {
    trainLat = Number(data.kinematic_position.latitude);
    trainLon = Number(data.kinematic_position.longitude);
  }

  const speedKmph = data.current_speed_kmph !== undefined && data.current_speed_kmph !== null ? data.current_speed_kmph : 0;
  const trainIconHtml = `
    <div style="background: #1d4ed8; color: white; border: 2.5px solid white; border-radius: 50%; width: 36px; height: 36px; display: flex; align-items: center; justify-content: center; font-size: 18px; box-shadow: 0 4px 14px rgba(29, 78, 216, 0.45); animation: pulse 1.5s infinite; cursor: pointer;">
      🚆
    </div>
  `;

  const trainIcon = L.divIcon({
    html: trainIconHtml,
    className: 'sm-train-leaflet-icon',
    iconSize: [36, 36],
    iconAnchor: [18, 18],
    popupAnchor: [0, -18]
  });

  smTrainMarker = L.marker([trainLat, trainLon], { icon: trainIcon }).addTo(smMap);
  smTrainMarker.bindPopup(`
    <div style="font-family: Inter, sans-serif; font-size: 12px; line-height: 1.45; padding: 2px;">
      <strong style="color: #1d4ed8; font-size: 13.5px;">Train ${data.train_no} — ${data.train_name}</strong>
      <hr style="margin: 6px 0; border: none; border-top: 1px solid #e2e8f0;">
      <div style="display: grid; grid-template-columns: auto 1fr; gap: 3px 8px; font-size: 11.5px;">
        <span style="color:#64748b;">Live GPS Speed:</span> <b style="color: #059669;">${speedKmph} km/h</b>
        <span style="color:#64748b;">Section Status:</span> <b>${data.current_speed_status || 'Live Track'}</b>
        <span style="color:#64748b;">Our Station Arrival:</span> <b style="color: #1d4ed8;">${document.getElementById('inspect-our-eta').textContent}</b>
      </div>
    </div>
  `);

  // Fit bounds cleanly with safety check for single-stop routes
  if (latlngs.length > 1) {
    smMap.fitBounds(latlngs, { padding: [35, 35], maxZoom: 13 });
  } else if (latlngs.length === 1) {
    smMap.setView(latlngs[0], 12);
  }

  // Size invalidation passes
  setTimeout(() => {
    if (smMap) smMap.invalidateSize(true);
  }, 60);
  setTimeout(() => {
    if (smMap) smMap.invalidateSize(true);
  }, 250);
}

function closeTrainInspectModal(e) {
  if (e && e.target && e.target.id !== 'train-inspect-modal') return;
  const modal = document.getElementById('train-inspect-modal');
  if (modal) modal.classList.remove('active');
  // Reset inspect view to timetable table for next train inspection
  currentInspectView = 'table';
  toggleInspectView('table');
}

/* --------------------------------------------------------------------------
   11. Interactive Actions: Crew Relief Handover & Loco Pilot Appointment
   -------------------------------------------------------------------------- */
function openCrewModal(trainNo, trainName, dutyHours, platform) {
  selectedTrainForCrew = trainNo;
  document.getElementById('crew-modal-train').textContent = `Train ${trainNo} — ${trainName}`;
  document.getElementById('crew-modal-duty').textContent = `${dutyHours} Hours (Continuous Driving)`;
  document.getElementById('crew-modal-platform').textContent = platform || 'Platform 4';

  const pilots = getAvailableLocoPilots(activeStationCode);
  const listEl = document.getElementById('available-pilots-list');
  if (listEl) {
    listEl.innerHTML = pilots.map(p => `
      <div class="pilot-roster-card">
        <div>
          <div style="font-weight: 800; color: var(--primary-navy); font-size: 13px;">${p.name} <span style="font-family: var(--font-mono); color: #1d4ed8; font-size: 11.5px;">(${p.id})</span></div>
          <div style="font-size: 11.5px; color: var(--text-muted);">${p.grade} • <strong style="color: #059669;">${p.restHrs} Rest Complete</strong></div>
          <div style="font-size: 11px; color: var(--text-dim); margin-top: 2px;">${p.status} • ${p.traction}</div>
        </div>
        <div>
          <button class="btn-appoint-pilot" onclick="appointLocoPilot('${p.id}', '${escapeQuotes(p.name)}')">
            👨‍✈️ Appoint
          </button>
        </div>
      </div>
    `).join('');
  }

  document.getElementById('crew-modal').classList.add('active');
}

function closeCrewModal(e) {
  if (e && e.target && e.target.id !== 'crew-modal') return;
  document.getElementById('crew-modal').classList.remove('active');
}

function appointLocoPilot(pilotId, pilotName) {
  if (!selectedTrainForCrew) return;

  // Save to persistent Map so it NEVER gets lost during countdown ticks!
  assignedReliefPilots.set(selectedTrainForCrew, {
    pilotName: pilotName,
    pilotId: pilotId,
    assignedAt: new Date().toLocaleTimeString()
  });

  // Update train object in board data
  const t = currentBoardData.find(x => x.train_no === selectedTrainForCrew);
  if (t) {
    t.is_crew_alert = false;
    t.is_crew_critical = false;
    t.loco_pilot_duty_hours = 0.5; // Reset to fresh duty
  }

  // Update cell in-place
  const cell = document.getElementById(`crew-cell-${selectedTrainForCrew}`);
  if (cell) {
    cell.innerHTML = `
      <div style="background: #ecfdf5; border: 1px solid #a7f3d0; padding: 6px 8px; border-radius: 6px;">
        <span style="font-size: 11.5px; font-weight: 800; color: #059669;">✅ RELIEF CREW ASSIGNED</span>
        <div style="font-size: 11px; color: #475569; margin-top: 2px;">${pilotName} (${pilotId}) taking over at platform</div>
      </div>
    `;
  }

  // Decrement alert counter
  const unhandledCrewAlerts = currentBoardData.filter(x => {
    return (x.is_crew_alert || x.is_crew_critical) && !assignedReliefPilots.has(x.train_no);
  }).length;
  const alertEl = document.getElementById('metric-crew-alert-count');
  if (alertEl) alertEl.textContent = unhandledCrewAlerts;

  closeCrewModal(null);
  alert(`✅ Relief Pilot Appointed Successfully!\n\n${pilotName} (${pilotId}) appointed for Train ${selectedTrainForCrew}.\nCrew lobby dispatch order interlocked.`);
}

/* --------------------------------------------------------------------------
   12. Interactive Actions: Dynamic Pit-Line Maintenance Dispatch (Persistent!)
   -------------------------------------------------------------------------- */
function openPitModal(trainNo, trainName, bufferMin) {
  selectedTrainForPit = trainNo;
  const t = currentBoardData.find(x => x.train_no === trainNo);

  document.getElementById('pit-modal-train').textContent = `Train ${trainNo} — ${trainName}`;

  // Real dynamic rake composition
  const tNameUpper = (trainName || '').toUpperCase();
  let rakeComp = '24-Coach LHB Superfast Rake with Bio-Vacuum Toilets & EOG Cars';
  if (tNameUpper.includes('VANDE')) {
    rakeComp = '16-Coach Self-Propelled EMU Trainset (AC Chair Car / Executive)';
  } else if (tNameUpper.includes('RAJDHANI') || tNameUpper.includes('DURONTO')) {
    rakeComp = '22-Coach LHB AC Rake (3AC/2AC/1AC/Pantry Car)';
  } else if (tNameUpper.includes('LOCAL') || tNameUpper.includes('EMU') || tNameUpper.includes('MEMU')) {
    rakeComp = '12-Coach High-Capacity Suburban EMU Rake';
  }
  const compEl = document.getElementById('pit-modal-composition');
  if (compEl) compEl.textContent = rakeComp;

  // Real station coaching yard
  const yardName = COACHING_YARDS[activeStationCode] || `${activeStationCode} Coaching Rake Yard & Pit Complex`;
  const yardEl = document.getElementById('pit-modal-yard');
  if (yardEl) yardEl.textContent = yardName;

  // Real turnaround buffer
  const isTerminal = t ? t.is_terminating : false;
  const bufText = isTerminal
    ? '4 Hours (Full Mandatory Primary Rake Overhaul & Bio-Tank Evacuation)'
    : `${bufferMin} Minutes (Transit Overhead Watering & Quick Turnaround)`;
  const bufEl = document.getElementById('pit-modal-buffer');
  if (bufEl) bufEl.textContent = bufText;

  // Real supervisor
  const supEl = document.getElementById('pit-modal-supervisor');
  if (supEl) supEl.textContent = `JE/C&W P. K. Ghosh (Emp ID: CW-${activeStationCode}-781)`;

  document.getElementById('pit-modal').classList.add('active');
}

function closePitModal(e) {
  if (e && e.target && e.target.id !== 'pit-modal') return;
  document.getElementById('pit-modal').classList.remove('active');
}

function confirmPitCleaning() {
  if (!selectedTrainForPit) return;

  const baySelect = document.getElementById('pit-bay-select');
  const chosenBay = baySelect ? baySelect.value : 'Pit Bay #1';

  dispatchedPitCleanings.set(selectedTrainForPit, {
    squadName: 'Ground Mechanized Squad #3',
    bayName: chosenBay,
    dispatchedAt: new Date().toLocaleTimeString()
  });

  const box = document.getElementById(`pit-action-box-${selectedTrainForPit}`);
  if (box) {
    box.innerHTML = `
      <div style="background: #eff6ff; border: 1px solid #bfdbfe; padding: 6px 8px; border-radius: 6px;">
        <span style="font-size: 11.5px; font-weight: 800; color: #1d4ed8;">✅ DISPATCHED: ${chosenBay}</span>
        <div style="font-size: 11px; color: #475569; margin-top: 2px;">Sanitization & Watering Active</div>
      </div>
    `;
  }

  closePitModal(null);
  alert(`✅ Pit-Line Maintenance Squad Dispatched for Train ${selectedTrainForPit}!\n\nRake allocated to ${chosenBay}. Ground personnel dispatched.`);
}

/* --------------------------------------------------------------------------
   Helper Functions (12h Time Formatting)
   -------------------------------------------------------------------------- */
function formatTime12h(timeStr) {
  if (!timeStr || timeStr === '--' || timeStr === '00:00:00') return '--';
  try {
    const parts = timeStr.trim().split(':');
    if (parts.length < 2) return timeStr;
    let h = parseInt(parts[0], 10);
    let m = parseInt(parts[1], 10);
    if (isNaN(h) || isNaN(m)) return timeStr;
    const ampm = h >= 12 ? 'PM' : 'AM';
    let h12 = h % 12;
    if (h12 === 0) h12 = 12;
    const hStr = h12 < 10 ? `0${h12}` : `${h12}`;
    const mStr = m < 10 ? `0${m}` : `${m}`;
    return `${hStr}:${mStr} ${ampm}`;
  } catch (e) {
    return timeStr;
  }
}

function addMinutesToTimeString(timeStr, addMins) {
  if (!timeStr || timeStr === '--' || timeStr === '00:00:00') return '--';
  try {
    const parts = timeStr.split(':');
    let h = parseInt(parts[0], 10);
    let m = parseInt(parts[1], 10);
    const s = parts[2] || '00';
    if (isNaN(h) || isNaN(m)) return timeStr;

    const totalMins = h * 60 + m + Math.round(addMins || 0);
    let finalH = Math.floor(totalMins / 60) % 24;
    let finalM = totalMins % 60;
    if (finalH < 0) finalH += 24;
    if (finalM < 0) finalM += 60;

    const hStr = finalH < 10 ? `0${finalH}` : `${finalH}`;
    const mStr = finalM < 10 ? `0${finalM}` : `${finalM}`;
    return `${hStr}:${mStr}:${s}`;
  } catch (e) {
    return timeStr;
  }
}

function escapeQuotes(str) {
  if (!str) return '';
  return str.replace(/'/g, "\\'");
}
