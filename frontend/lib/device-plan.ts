// What a parent tells the home page before she has a plan: her town and her kids' ages. They stay
// in this browser. They go to the API to look up camps, which keeps nothing, and are saved to a
// family only when she opens the planner, asks the assistant or signs in (carryPlan).
import { loadFamily, type Family } from '@/lib/agent'
import { answerBrief } from '@/lib/summer'

const KEY = 'bunkcheck.plan'

export interface DevicePlan { town: string; ages: number[] }

export function devicePlan(): DevicePlan | null {
  try {
    const p = JSON.parse(localStorage.getItem(KEY) ?? 'null')
    if (typeof p?.town !== 'string' || !p.town) return null
    return { town: p.town, ages: Array.isArray(p.ages) ? p.ages.filter((a: unknown) => typeof a === 'number') : [] }
  } catch { return null }
}

export function keepPlan(plan: DevicePlan) {
  try { localStorage.setItem(KEY, JSON.stringify(plan)) } catch { /* private window: the weeks still show */ }
}

function dropPlan() {
  try { localStorage.removeItem(KEY) } catch { /* nothing kept */ }
}

/** Save what this browser holds to her family, once. Answers the family already has win. */
export async function carryPlan(family: Family): Promise<Family> {
  const plan = devicePlan()
  if (!plan) return family
  if (family.profile.home_location || family.profile.kids?.length) { dropPlan(); return family }
  await answerBrief(family.id, {
    home_location: plan.town,
    ...(plan.ages.length ? { kids: plan.ages.map(age => ({ age })) } : {}),
  })
  dropPlan()
  return loadFamily()
}
