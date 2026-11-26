export const INDIAN_WHEAT_STATES = [
  'Punjab',
  'Haryana',
  'Uttar Pradesh',
  'Madhya Pradesh',
  'Rajasthan',
  'Bihar',
  'Gujarat',
  'Maharashtra',
  'Uttarakhand',
  'Himachal Pradesh',
  'Jammu & Kashmir',
  'West Bengal',
  'Jharkhand',
  'Assam',
  'Karnataka',
  'Other Indian State',
];

export const GROWTH_STAGES = [
  'Seedling / Crown Root Initiation (CRI)',
  'Tillering',
  'Stem Elongation / Jointing',
  'Booting',
  'Heading / Flowering (Anthesis)',
  'Milk / Dough Grain Filling',
  'Ripening / Pre-Harvest',
];

export const SOWING_SEASONS = [
  'Timely Sown (Rabi — Nov)',
  'Early Sown (Late Oct)',
  'Late Sown (Dec)',
  'Very Late Sown',
];

export const CATEGORY_STYLES = {
  healthy: {
    label: 'Healthy Crop',
    badgeBg: 'bg-emerald-50 text-emerald-800 border-emerald-200',
    dot: 'bg-emerald-500',
  },
  disease: {
    label: 'Fungal / Crop Disease',
    badgeBg: 'bg-amber-50 text-amber-900 border-amber-200',
    dot: 'bg-amber-500',
  },
  pest: {
    label: 'Insect / Mite Pest',
    badgeBg: 'bg-rose-50 text-rose-800 border-rose-200',
    dot: 'bg-rose-500',
  },
};

export function formatDateTime(iso) {
  if (!iso) return '—';
  try {
    return new Date(iso).toLocaleString(undefined, {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return iso;
  }
}
