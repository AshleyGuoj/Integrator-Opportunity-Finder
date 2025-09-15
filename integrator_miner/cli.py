"""Command line interface using Typer."""

import typer
from pathlib import Path
from typing import Optional
import json

from .config import Config
from .pipeline import IntegratorMinerPipeline
from .logging_conf import setup_logging

app = typer.Typer(name="integrator-miner", help="Warehouse automation integrator opportunity miner")


@app.command()
def run(
    mode: str = typer.Option(..., help="Processing mode: CA, TX, IL, or SWEEPER"),
    owner: str = typer.Option(..., help="Owner/processor name"),
    config: str = typer.Option("configs/miner.yaml", help="Configuration file path"),
    topk: Optional[int] = typer.Option(None, help="Override deep_process_top_k"),
    outdir: Optional[str] = typer.Option(None, help="Override output directory"),
    log_level: str = typer.Option("INFO", help="Logging level"),
    log_file: Optional[str] = typer.Option(None, help="Log file path")
):
    """Run the integrator opportunity miner."""
    
    # Setup logging
    setup_logging(log_level, log_file)
    
    try:
        # Load configuration
        cfg = Config(config)
        
        # Apply overrides
        if topk:
            cfg._config['fetch']['deep_process_top_k'] = topk
        
        if outdir:
            cfg._config['output']['excel_dir'] = outdir
        
        # Validate mode
        valid_modes = ["CA", "TX", "IL", "SWEEPER"]
        if mode not in valid_modes:
            typer.echo(f"Error: Invalid mode '{mode}'. Must be one of: {', '.join(valid_modes)}")
            raise typer.Exit(1)
        
        # Initialize and run pipeline
        pipeline = IntegratorMinerPipeline(cfg)
        
        typer.echo(f"🚀 Starting integrator opportunity mining...")
        typer.echo(f"   Mode: {mode}")
        typer.echo(f"   Owner: {owner}")
        typer.echo(f"   Config: {config}")
        
        opportunities_found = pipeline.run_batch(mode, owner)
        
        typer.echo(f"✅ Processing complete!")
        typer.echo(f"   Found {opportunities_found} opportunities")
        typer.echo(f"   Excel file: {pipeline.excel_manager.get_current_filepath()}")
        
    except FileNotFoundError as e:
        typer.echo(f"❌ Error: {e}")
        raise typer.Exit(1)
    except Exception as e:
        typer.echo(f"❌ Unexpected error: {e}")
        raise typer.Exit(1)


@app.command()
def weekly_report(
    config: str = typer.Option("configs/miner.yaml", help="Configuration file path"),
    output: Optional[str] = typer.Option(None, help="Output file for report (JSON)")
):
    """Generate weekly summary report."""
    
    setup_logging("INFO")
    
    try:
        cfg = Config(config)
        pipeline = IntegratorMinerPipeline(cfg)
        
        typer.echo("📊 Generating weekly report...")
        
        report = pipeline.generate_weekly_report()
        
        if not report:
            typer.echo("No data available for weekly report")
            return
        
        # Display summary
        typer.echo("\n📈 Weekly Summary:")
        typer.echo(f"   Total opportunities: {report['total_opportunities']}")
        typer.echo(f"   New this week: {report['new_this_week']}")
        typer.echo(f"   High score (≥60): {report['high_score_opportunities']}")
        typer.echo(f"   With budget: {report['opportunities_with_budget']}")
        typer.echo(f"   Cooperation open: {report['cooperation_open']}")
        typer.echo(f"   Average score: {report['average_score']:.1f}")
        
        if report['top_states']:
            typer.echo(f"\n🗺️  Top States:")
            for state, count in report['top_states'].items():
                typer.echo(f"   {state}: {count}")
        
        if report['top_industries']:
            typer.echo(f"\n🏭 Top Industries:")
            for industry, count in report['top_industries'].items():
                typer.echo(f"   {industry}: {count}")
        
        typer.echo(f"\n📁 Excel file: {report['excel_file']}")
        
        # Save to file if requested
        if output:
            with open(output, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            typer.echo(f"📄 Report saved to: {output}")
            
    except Exception as e:
        typer.echo(f"❌ Error generating report: {e}")
        raise typer.Exit(1)


@app.command()
def test_config(
    config: str = typer.Option("configs/miner.yaml", help="Configuration file path")
):
    """Test configuration file."""
    
    try:
        cfg = Config(config)
        
        typer.echo("✅ Configuration loaded successfully!")
        typer.echo(f"   Serper API Key: {'✓ Set' if cfg.serper_api_key else '❌ Not set'}")
        typer.echo(f"   Ollama Model: {cfg.ollama_model}")
        typer.echo(f"   States: {', '.join(cfg.states)}")
        typer.echo(f"   Industries: {', '.join(cfg.industries)}")
        typer.echo(f"   Output Dir: {cfg.output_config['excel_dir']}")
        
        # Test query generation
        from .queries import get_queries_for_mode
        
        for mode in ["CA", "TX", "IL", "SWEEPER"]:
            queries = get_queries_for_mode(mode, cfg.query_sets, cfg.states, cfg.industries)
            typer.echo(f"   {mode} queries: {len(queries)}")
        
    except Exception as e:
        typer.echo(f"❌ Configuration error: {e}")
        raise typer.Exit(1)


@app.command()
def version():
    """Show version information."""
    from . import __version__
    typer.echo(f"Integrator Opportunity Miner v{__version__}")


if __name__ == "__main__":
    app() 