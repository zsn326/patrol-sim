export const MAP_SIZE = 500
export const CELL_SIZE = 20
export const GRID_WIDTH = 25
export const GRID_HEIGHT = 25

export const clampMapCoordinate = (value) =>
  Math.max(0, Math.min(MAP_SIZE, Math.round(Number(value) || 0)))

export const pointToCellIndex = (
  point,
  gridWidth = GRID_WIDTH,
  gridHeight = GRID_HEIGHT,
  cellSize = CELL_SIZE,
) => {
  const x = clampMapCoordinate(point?.x)
  const y = clampMapCoordinate(point?.y)
  const column = Math.min(gridWidth - 1, Math.floor(x / cellSize))
  const row = Math.min(gridHeight - 1, Math.floor(y / cellSize))
  return row * gridWidth + column
}

export const cellCenter = (
  index,
  gridWidth = GRID_WIDTH,
  cellSize = CELL_SIZE,
) => {
  const row = Math.floor(index / gridWidth)
  const column = index % gridWidth
  return {
    x: column * cellSize + cellSize / 2,
    y: row * cellSize + cellSize / 2,
  }
}

export const cellsInRectangle = (
  start,
  end,
  gridWidth = GRID_WIDTH,
  gridHeight = GRID_HEIGHT,
  cellSize = CELL_SIZE,
) => {
  const startCell = pointToCellIndex(start, gridWidth, gridHeight, cellSize)
  const endCell = pointToCellIndex(end, gridWidth, gridHeight, cellSize)
  const startRow = Math.floor(startCell / gridWidth)
  const startColumn = startCell % gridWidth
  const endRow = Math.floor(endCell / gridWidth)
  const endColumn = endCell % gridWidth
  const cells = []

  for (let row = Math.min(startRow, endRow); row <= Math.max(startRow, endRow); row += 1) {
    for (
      let column = Math.min(startColumn, endColumn);
      column <= Math.max(startColumn, endColumn);
      column += 1
    ) {
      cells.push(row * gridWidth + column)
    }
  }

  return cells
}

export const normalizeCells = (cells) => [...new Set(cells)].sort((a, b) => a - b)

export const updateCellSet = (currentCells, changedCells, blocked) => {
  const next = new Set(currentCells)
  for (const cell of changedCells) {
    if (blocked) next.add(cell)
    else next.delete(cell)
  }
  return normalizeCells(next)
}

export const cellsBetween = (
  startIndex,
  endIndex,
  gridWidth = GRID_WIDTH,
) => {
  const startRow = Math.floor(startIndex / gridWidth)
  const startColumn = startIndex % gridWidth
  const endRow = Math.floor(endIndex / gridWidth)
  const endColumn = endIndex % gridWidth
  const steps = Math.max(
    Math.abs(endRow - startRow),
    Math.abs(endColumn - startColumn),
  )

  if (steps === 0) return [startIndex]

  const cells = []
  for (let step = 0; step <= steps; step += 1) {
    const row = Math.round(startRow + ((endRow - startRow) * step) / steps)
    const column = Math.round(
      startColumn + ((endColumn - startColumn) * step) / steps,
    )
    cells.push(row * gridWidth + column)
  }
  return normalizeCells(cells)
}
