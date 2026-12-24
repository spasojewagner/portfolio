/** Everything the page animates in the landscape. Change a value, then call the scene's `invalidate()`. */
export const view = {
  fly: 0, // 0 beside the hiker, 1 high above the gorge
  land: 0, // the way back down at the end of the page
  sun: 0, // 0 before dawn, 1 risen
  map: 0, // how far the contour map has climbed over the terrain
  paper: 0, // 0 night map, 1 day map
  rise: 0, // the name coming out of the mist
  along: 0, across: 0, turn: 0, // metres and radians the map drifts while reading
  mx: 0, my: 0, // pointer, -1 to 1
}
