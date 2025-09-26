import networkx as nx

class GraphAnalyzer:
    def __init__(self, ckg: nx.MultiDiGraph):
        self.ckg = ckg

    def enrich_with_metrics(self) -> nx.MultiDiGraph:
        self.calculate_pagerank()
        self.calculate_betweenness()
        self.calculate_degree_centrality()
        return self.ckg

    def _get_call_subgraph(self) -> nx.DiGraph:
        """Extracts a simple directed graph of Function-to-Function CALLS, including external."""
        call_graph = nx.DiGraph()
        for u, v, data in self.ckg.edges(data=True):
            if data.get('type') == 'CALLS':
                # Allow ExternalFunction as well
                u_type = self.ckg.nodes[u].get('type')
                v_type = self.ckg.nodes[v].get('type')
                if u_type in ['Function', 'ExternalFunction'] and v_type in ['Function', 'ExternalFunction']:
                    call_graph.add_edge(u, v)
        return call_graph

    def calculate_pagerank(self):
        call_graph = self._get_call_subgraph()
        if not call_graph.nodes:
            pagerank = {}
        else:
            pagerank = nx.pagerank(call_graph, alpha=0.85)
        nx.set_node_attributes(self.ckg, pagerank, 'pagerank')
        # Set default for non-function nodes
        nx.set_node_attributes(self.ckg, {n: 0.0 for n in self.ckg.nodes if 'pagerank' not in self.ckg.nodes[n]}, 'pagerank')

    def calculate_betweenness(self):
        call_graph = self._get_call_subgraph()
        # Note: Betweenness centrality is computationally expensive on large graphs
        if not call_graph.nodes:
            betweenness = {}
        else:
            betweenness = nx.betweenness_centrality(call_graph, normalized=True)
        nx.set_node_attributes(self.ckg, betweenness, 'betweenness')
        nx.set_node_attributes(self.ckg, {n: 0.0 for n in self.ckg.nodes if 'betweenness' not in self.ckg.nodes[n]}, 'betweenness')

    def calculate_degree_centrality(self):
        call_graph = self._get_call_subgraph()
        if not call_graph.nodes:
            in_degree, out_degree = {}, {}
        else:
            in_degree = call_graph.in_degree()
            out_degree = call_graph.out_degree()
        
        nx.set_node_attributes(self.ckg, dict(in_degree), 'in_degree')
        nx.set_node_attributes(self.ckg, dict(out_degree), 'out_degree')
        nx.set_node_attributes(self.ckg, {n: 0 for n in self.ckg.nodes if 'in_degree' not in self.ckg.nodes[n]}, 'in_degree')
        nx.set_node_attributes(self.ckg, {n: 0 for n in self.ckg.nodes if 'out_degree' not in self.ckg.nodes[n]}, 'out_degree')