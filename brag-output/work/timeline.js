// Shared timeline constants for video + audio (30fps, 120 BPM => 0.5s per beat)
const TL = {
  fps: 30,
  duration: 20.0,
  bpm: 120,
  beat: 0.5,
  scenes: { s1: 0.0, s2: 2.5, s3: 5.0, s4: 10.5, s5: 15.0 },
  cuts: [2.5, 5.0, 10.5, 15.0],
  // sandbox: 7 cursor clicks (eighths) then auto-erase of 5 nodes
  clicks: [5.45, 5.70, 5.95, 6.20, 6.45, 6.70, 6.95],
  autoClick: 7.35,
  autoDeletes: [7.42, 7.50, 7.58, 7.66, 7.74],
  // ambient deletions in the abstract net behind the type
  ambient: [2.88, 3.38, 3.88],
  bars: [7.95, 8.45],
  accuracy: 8.35,
  stamp: 8.75,
  // stat landings in scene 4: all three count from the cut, staggered finishes
  stats: [10.46, 10.46, 10.46],
  statDur: [0.60, 0.74, 0.88],
  statTicks: [10.52, 10.86, 11.22],
};

if (typeof module !== 'undefined' && module.exports) module.exports = TL;
