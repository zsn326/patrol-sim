export const easeInOut = (progress) =>
  progress * progress * (3 - 2 * progress)

export const headingForVector = (dx, dy) => {
  if (dx === 0 && dy === 0) return null
  if (Math.abs(dx) >= Math.abs(dy)) return dx >= 0 ? 0 : 180
  return dy >= 0 ? 90 : 270
}

export const directionForHeading = (heading) => {
  if (heading === 0) return 'east'
  if (heading === 90) return 'south'
  if (heading === 180) return 'west'
  return 'north'
}

export const interpolateRobot = (from, to, progress) => {
  const clamped = Math.max(0, Math.min(1, progress))
  const eased = easeInOut(clamped)
  const heading = headingForVector(to.x - from.x, to.y - from.y)
  return {
    ...from,
    x: from.x + (to.x - from.x) * eased,
    y: from.y + (to.y - from.y) * eased,
    ...(heading === null
      ? {}
      : {
          heading,
          direction: directionForHeading(heading),
          status: 'moving',
        }),
  }
}
