// ---------------------------------------------------------------------------
// Appointment buffer (H148) — pure, no database access
// ---------------------------------------------------------------------------
//
// A tenant may require a minimum idle gap (preparation / cleanup) between two
// blocking appointments of the same professional or resource. The rule is
// expressed once, here, and reused by every flow that checks collisions:
// the availability engine, internal creation, public booking confirmation
// and rescheduling.
//
// Two appointments A and B respect a buffer of N minutes when the gap between
// them is >= N. Equivalently: B collides with A when A overlaps B's range
// expanded by N minutes on both sides. With N = 0 the expanded range is the
// range itself, i.e. the exact behavior that existed before H148.
// ---------------------------------------------------------------------------

const MS_PER_MINUTE = 60_000;

export const toBufferMs = (bufferMinutes: number): number =>
  Math.max(0, Math.trunc(bufferMinutes)) * MS_PER_MINUTE;

export type BufferedCollisionWindow = {
  /** Existing appointments ending after this instant may collide. */
  collisionStartAt: Date;
  /** Existing appointments starting before this instant may collide. */
  collisionEndAt: Date;
};

/**
 * Returns the range against which existing blocking appointments must be
 * tested with the usual half-open overlap rule:
 *   existing.startAt < collisionEndAt && existing.endAt > collisionStartAt
 */
export const getBufferedCollisionWindow = ({
  startAt,
  endAt,
  bufferMinutes,
}: {
  startAt: Date;
  endAt: Date;
  bufferMinutes: number;
}): BufferedCollisionWindow => {
  const bufferMs = toBufferMs(bufferMinutes);

  return {
    collisionStartAt: new Date(startAt.getTime() - bufferMs),
    collisionEndAt: new Date(endAt.getTime() + bufferMs),
  };
};
