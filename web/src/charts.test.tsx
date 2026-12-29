import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";
import { PartsBar, Ring, Spark } from "./charts";

afterEach(cleanup);

test.each([
  [0, 10, "0%", null, false],
  [999, 1000, "99%", "99.9 100", false], // only whole if nothing is missing
  [10, 10, "100%", "100 100", true],
  [0, 0, "100%", "100 100", true],
])("a ring of %d of %d", (done, all, text, dash, isWhole) => {
  render(<Ring done={done} all={all} label="Megvan" />);
  const ring = screen.getByRole("img", { name: "Megvan" });
  expect(ring.textContent).toBe(text);
  expect(ring.querySelector(".part")?.getAttribute("stroke-dasharray") ?? null).toBe(dash);
  expect(ring.classList.contains("whole")).toBe(isWhole);
});

test("a bar leaves out what is empty, and there is none of nothing", () => {
  const { container, rerender } = render(
    <PartsBar
      parts={[
        { kind: "a", amount: 1 },
        { kind: "b", amount: 0 },
        { kind: "c", amount: 3, now: true },
      ]}
    />,
  );
  const pieces = [...container.querySelectorAll<HTMLElement>(".piece")];
  expect(pieces.map((piece) => [piece.className, piece.style.flexGrow])).toEqual([
    ["piece a", "25"],
    ["piece c now", "75"],
  ]);
  rerender(<PartsBar parts={[{ kind: "a", amount: 0 }]} />);
  expect(container.innerHTML).toBe("");
});

test("the values grow from the right, and the pointed one is told", () => {
  const pointed: (number | null)[] = [];
  const spark = (mark: number | null) => (
    <Spark
      lines={[
        { kind: "a", values: [5, 10, 0], isFilled: true },
        { kind: "b", values: [20, 0, 0] },
      ]}
      room={5}
      pointed={mark}
      onPoint={(index) => pointed.push(index)}
    />
  );
  const { container, rerender } = render(spark(null));
  const svg = container.querySelector("svg") as SVGSVGElement;
  const points = (what: string) => svg.querySelector(what)?.getAttribute("points");
  expect(points(".a polyline")).toBe("2,0.75 3,0.5 4,1"); // on the scale of the other one
  expect(points(".b polyline")).toBe("2,0 3,1 4,1");
  expect(points(".a polygon")).toBe("2,1 2,0.75 3,0.5 4,1 4,1");
  expect(points(".b polygon")).toBeUndefined();
  svg.getBoundingClientRect = () => ({ left: 100, width: 40 }) as DOMRect;
  for (const clientX of [130, 101, 140]) {
    fireEvent(svg, new MouseEvent("pointermove", { bubbles: true, clientX }));
  }
  fireEvent(svg, new MouseEvent("pointerout", { bubbles: true }));
  expect(pointed).toEqual([1, null, 2, null]);
  expect(svg.querySelector("line:not(.base)")).toBeNull();
  rerender(spark(2));
  expect(svg.querySelector("line:not(.base)")?.getAttribute("x1")).toBe("4");
});
