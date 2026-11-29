import { describe, expect, it } from 'vitest'

import {
  cellCenter,
  cellsBetween,
  cellsInRectangle,
  clampMapCoordinate,
  pointToCellIndex,
  updateCellSet,
} from './grid'

describe('grid utilities', () => {
  it('clamps points to the map boundary', () => {
    expect(clampMapCoordinate(-10)).toBe(0)
    expect(clampMapCoordinate(500)).toBe(500)
    expect(clampMapCoordinate(501)).toBe(500)
  })

  it('maps a boundary point to the last valid cell', () => {
    expect(pointToCellIndex({ x: 500, y: 500 })).toBe(624)
    expect(pointToCellIndex({ x: 10, y: 10 })).toBe(0)
  })

  it('returns the center for a grid cell', () => {
    expect(cellCenter(0)).toEqual({ x: 10, y: 10 })
    expect(cellCenter(624)).toEqual({ x: 490, y: 490 })
  })

  it('returns a normalized rectangle without relying on drag direction', () => {
    const cells = cellsInRectangle({ x: 50, y: 50 }, { x: 10, y: 10 })

    expect(cells).toEqual([0, 1, 2, 25, 26, 27, 50, 51, 52])
  })

  it('adds and removes cells without duplicates', () => {
    const painted = updateCellSet([1, 2], [2, 3, 3], true)
    const erased = updateCellSet(painted, [1], false)

    expect(painted).toEqual([1, 2, 3])
    expect(erased).toEqual([2, 3])
  })

  it('fills grid cells between two fast pointer positions', () => {
    expect(cellsBetween(0, 4)).toEqual([0, 1, 2, 3, 4])
    expect(cellsBetween(0, 52)).toEqual([0, 26, 52])
  })
})
