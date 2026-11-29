import { describe, expect, it } from 'vitest'

import { interpolateRobot } from './animation'

describe('task animation', () => {
  it('moves the robot continuously between grid centers', () => {
    const from = { x: 20, y: 40, heading: 0, direction: 'east', status: 'moving' }
    const to = { x: 60, y: 40 }

    const halfway = interpolateRobot(from, to, 0.5)
    const finished = interpolateRobot(from, to, 1)

    expect(halfway.x).toBe(40)
    expect(halfway.y).toBe(40)
    expect(finished.x).toBe(60)
    expect(finished.direction).toBe('east')
  })

  it('updates heading when the next grid cell is above the robot', () => {
    const from = { x: 20, y: 40, heading: 0, direction: 'east', status: 'moving' }
    const to = { x: 20, y: 20 }

    const halfway = interpolateRobot(from, to, 0.5)

    expect(halfway.y).toBe(30)
    expect(halfway.heading).toBe(270)
    expect(halfway.direction).toBe('north')
  })
})
