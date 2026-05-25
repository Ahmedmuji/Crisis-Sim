#!/usr/bin/env python3
"""
Aggregate results from individual runs into summary CSV and generate plots.
"""
import os
import json
import csv
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import numpy as np

def aggregate_results():
    """Aggregate all individual run results into summary CSV."""
    results_dir = Path("results/raw")
    agg_dir = Path("results/agg")
    plots_dir = Path("results/plots")
    
    # Create directories
    agg_dir.mkdir(exist_ok=True)
    plots_dir.mkdir(exist_ok=True)
    
    # Collect all results (use extended files for CSV aggregation)
    all_results = []
    for json_file in results_dir.glob("*_extended.json"):
        with open(json_file, 'r') as f:
            data = json.load(f)
            all_results.append(data)
    
    if not all_results:
        print("No results found in results/raw/")
        return
    
    # Convert to DataFrame
    df = pd.DataFrame(all_results)
    
    # Save aggregated CSV
    csv_path = agg_dir / "summary.csv"
    df.to_csv(csv_path, index=False)
    print(f"Saved aggregated results to {csv_path}")
    
    # Generate summary statistics
    summary_stats = df.groupby(['strategy', 'map']).agg({
        'rescued': ['mean', 'std', 'min', 'max'],
        'deaths': ['mean', 'std', 'min', 'max'],
        'crisis_score': ['mean', 'std', 'min', 'max'],
        'fires_extinguished': ['mean', 'std'],
        'roads_cleared': ['mean', 'std'],
        'hospital_overflow_events': ['mean', 'std'],
        'invalid_json': ['mean', 'std'],
        'avg_rescue_time': ['mean', 'std']
    }).round(2)
    
    summary_path = agg_dir / "summary_stats.csv"
    summary_stats.to_csv(summary_path)
    print(f"Saved summary statistics to {summary_path}")
    
    return df

def generate_plots(df):
    """Generate various plots for analysis."""
    plots_dir = Path("results/plots")
    plots_dir.mkdir(exist_ok=True)
    
    # Set style
    plt.style.use('seaborn-v0_8')
    sns.set_palette("husl")
    
    # 1. Bar plot: Rescued vs Deaths by Strategy and Map
    fig, axes = plt.subplots(1, 2, figsize=(15, 6))
    
    # Rescued by strategy and map
    pivot_rescued = df.pivot_table(values='rescued', index='map', columns='strategy', aggfunc='mean')
    pivot_rescued.plot(kind='bar', ax=axes[0], title='Average Survivors Rescued by Strategy and Map')
    axes[0].set_ylabel('Average Rescued')
    axes[0].legend(title='Strategy')
    axes[0].tick_params(axis='x', rotation=45)
    
    # Deaths by strategy and map
    pivot_deaths = df.pivot_table(values='deaths', index='map', columns='strategy', aggfunc='mean')
    pivot_deaths.plot(kind='bar', ax=axes[1], title='Average Deaths by Strategy and Map')
    axes[1].set_ylabel('Average Deaths')
    axes[1].legend(title='Strategy')
    axes[1].tick_params(axis='x', rotation=45)
    
    plt.tight_layout()
    plt.savefig(plots_dir / 'rescued_vs_deaths_by_strategy.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # 2. Line plot: Crisis Score over time (if we had time series data)
    fig, ax = plt.subplots(figsize=(12, 6))
    for strategy in df['strategy'].unique():
        strategy_data = df[df['strategy'] == strategy]
        ax.plot(strategy_data['map'], strategy_data['crisis_score'], 
                marker='o', label=f'{strategy}', linewidth=2)
    
    ax.set_title('Crisis Score by Strategy and Map')
    ax.set_xlabel('Map')
    ax.set_ylabel('Crisis Score')
    ax.legend(title='Strategy')
    ax.tick_params(axis='x', rotation=45)
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(plots_dir / 'crisis_score_by_strategy.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # 3. Box plot: Average rescue time per strategy
    fig, ax = plt.subplots(figsize=(10, 6))
    df.boxplot(column='avg_rescue_time', by='strategy', ax=ax)
    ax.set_title('Distribution of Average Rescue Time by Strategy')
    ax.set_xlabel('Strategy')
    ax.set_ylabel('Average Rescue Time (ticks)')
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(plots_dir / 'rescue_time_distribution.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # 4. Heatmap: Performance metrics
    metrics = ['rescued', 'deaths', 'fires_extinguished', 'roads_cleared', 'crisis_score']
    heatmap_data = df.groupby(['strategy', 'map'])[metrics].mean()
    
    fig, ax = plt.subplots(figsize=(12, 8))
    sns.heatmap(heatmap_data, annot=True, fmt='.2f', cmap='RdYlGn', ax=ax)
    ax.set_title('Performance Heatmap: Strategy vs Map')
    ax.set_xlabel('Metrics')
    ax.set_ylabel('Strategy - Map')
    
    plt.tight_layout()
    plt.savefig(plots_dir / 'performance_heatmap.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # 5. Scatter plot: Crisis Score vs Efficiency
    fig, ax = plt.subplots(figsize=(10, 6))
    for strategy in df['strategy'].unique():
        strategy_data = df[df['strategy'] == strategy]
        ax.scatter(strategy_data['crisis_score'], strategy_data['avg_rescue_time'], 
                  label=strategy, alpha=0.7, s=100)
    
    ax.set_xlabel('Crisis Score')
    ax.set_ylabel('Average Rescue Time (ticks)')
    ax.set_title('Crisis Score vs Rescue Time Efficiency')
    ax.legend(title='Strategy')
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(plots_dir / 'score_vs_efficiency.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"Generated plots in {plots_dir}/")

def main():
    """Main function to aggregate results and generate plots."""
    print("Aggregating results...")
    df = aggregate_results()
    
    if df is not None and not df.empty:
        print("Generating plots...")
        generate_plots(df)
        print("Analysis complete!")
    else:
        print("No data to analyze.")

if __name__ == "__main__":
    main()



