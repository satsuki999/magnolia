"use client";

import { MultiDirectedGraph } from "graphology";
import { useEffect, useEffectEvent, useRef } from "react";
import Sigma from "sigma";
import { extremityArrow } from "sigma/rendering";
import { ENTITY_TYPES, type CaseGraph } from "@/lib/api";

interface Props {
  data: CaseGraph;
  selectedId: string | null;
  editable: boolean;
  onSelect: (id: string | null) => void;
  onMove: (id: string, x: number, y: number) => void;
}

/** Les couleurs sont lues au montage : changer de thème doit remonter le composant (`key`). */
export function GraphView({ data, selectedId, editable, onSelect, onMove }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const renderer = useRef<Sigma>(null);
  const select = useEffectEvent(onSelect);
  const move = useEffectEvent(onMove);

  useEffect(() => {
    const element = container.current!;
    const { color: ink, borderTopColor: line, backgroundColor: surface } = getComputedStyle(element);
    const graph = new MultiDirectedGraph();
    const sigma = new Sigma(graph, element, {
      primitives: { edges: { extremities: [extremityArrow()], defaultHead: "arrow" } },
      settings: {
        enableNodeDrag: editable,
        enableEdgeEvents: true,
        renderEdgeLabels: data.relations.length <= 40,
        stagePadding: 60,
      },
      styles: {
        nodes: {
          x: { attribute: "x" },
          y: { attribute: "y" },
          labelColor: ink,
          backdropColor: surface,
          size: { whenState: "isHighlighted", then: 16, else: 11 },
          labelVisibility: { whenState: "isHighlighted", then: "visible", else: "auto" },
        },
        edges: {
          labelColor: ink,
          color: { whenState: "isHighlighted", then: ink, else: line },
          size: { whenState: "isHighlighted", then: 4, else: 2.5 },
        },
      },
    });
    sigma.on("clickNode", ({ node }) => select(node));
    sigma.on("clickEdge", ({ edge }) => select(edge));
    sigma.on("clickStage", () => select(null));
    sigma.on("nodeDragEnd", ({ node }) => {
      const { x, y } = graph.getNodeAttributes(node);
      move(node, x, y);
    });
    renderer.current = sigma as unknown as Sigma;
    return () => {
      sigma.kill();
      renderer.current = null;
    };
  }, [editable, data.relations.length]);

  useEffect(() => {
    const graph = renderer.current!.getGraph();
    const nodes = new Set(data.entities.map((entity) => entity.id));
    const edges = new Set(data.relations.map((relation) => relation.id));
    graph.forEachEdge((id) => void (edges.has(id) || graph.dropEdge(id)));
    graph.forEachNode((id) => void (nodes.has(id) || graph.dropNode(id)));
    for (const { id, label, type, status, x, y } of data.entities) {
      graph.mergeNode(id, {
        label,
        x,
        y,
        color: ENTITY_TYPES[type]?.color ?? "#8c9a90",
        opacity: status === "hypothesis" ? 0.6 : 1,
      });
    }
    for (const { id, type, from_id, to_id } of data.relations) {
      graph.mergeEdgeWithKey(id, from_id, to_id, { label: type.replaceAll("_", " ") });
    }
  }, [data, editable]);

  useEffect(() => {
    const sigma = renderer.current!;
    const graph = sigma.getGraph();
    if (!selectedId) return;
    const mark = (isHighlighted: boolean) => {
      if (graph.hasNode(selectedId)) sigma.setNodeState(selectedId, { isHighlighted });
      else if (graph.hasEdge(selectedId)) sigma.setEdgeState(selectedId, { isHighlighted });
    };
    mark(true);
    return () => {
      if (renderer.current === sigma) mark(false);
    };
  }, [selectedId, data, editable]);

  return (
    <div
      ref={container}
      role="img"
      aria-label={`Graphe : ${data.entities.length} entités, ${data.relations.length} relations. La liste des entités donne le même accès au clavier.`}
      className="border-line bg-surface text-ink absolute inset-0"
    />
  );
}
