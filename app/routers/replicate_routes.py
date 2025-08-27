from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel, Field, AnyHttpUrl
from typing import List, Optional, Dict, Any
import replicate

from app.deps.auth import require_token
from app.core.rate_limit import ensure_daily_quota_or_raise

router = APIRouter(prefix="/replicate", tags=["replicate"]) 


class BackgroundRemovalRequest(BaseModel):
	image: AnyHttpUrl


class URLResponse(BaseModel):
	url: AnyHttpUrl


class IdiogramCharacterRequest(BaseModel):
	prompt: str
	character_reference_image: AnyHttpUrl


class UpscaleRequest(BaseModel):
	image: AnyHttpUrl
	scale: int = Field(default=2, ge=1, le=4)


class ImageEditRequest(BaseModel):
	prompt: str
	image_input: List[AnyHttpUrl]


async def _enforce_quota(request: Request, token_payload: Dict[str, Any]) -> None:
	redis = request.app.state.redis
	subject = token_payload.get("sub") or token_payload.get("jti")
	await ensure_daily_quota_or_raise(redis, subject)


@router.post("/background-removal", response_model=URLResponse)
async def background_removal(request: Request, body: BackgroundRemovalRequest, token_payload: Dict[str, Any] = Depends(require_token)):
	await _enforce_quota(request, token_payload)
	try:
		output = replicate.run(
			"851-labs/background-remover:a029dff38972b5fda4ec5d75d7d1cd25aeff621d2cf4946a41055d7db66b80bc",
			input={"image": str(body.image)},
		)
		return URLResponse(url=str(output.url()))
	except Exception as e:
		raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))


@router.post("/idiogram-character", response_model=URLResponse)
async def idiogram_character(request: Request, body: IdiogramCharacterRequest, token_payload: Dict[str, Any] = Depends(require_token)):
	await _enforce_quota(request, token_payload)
	try:
		output = replicate.run(
			"ideogram-ai/ideogram-character",
			input={"prompt": body.prompt, "character_reference_image": str(body.character_reference_image)},
		)
		return URLResponse(url=str(output.url()))
	except Exception as e:
		raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))


@router.post("/upscale", response_model=URLResponse)
async def upscale(request: Request, body: UpscaleRequest, token_payload: Dict[str, Any] = Depends(require_token)):
	await _enforce_quota(request, token_payload)
	try:
		output = replicate.run(
			"nightmareai/real-esrgan:f121d640bd286e1fdc67f9799164c1d5be36ff74576ee11c803ae5b665dd46aa",
			input={"image": str(body.image), "scale": body.scale},
		)
		return URLResponse(url=str(output.url()))
	except Exception as e:
		raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))


@router.post("/image-edit", response_model=URLResponse)
async def image_edit(request: Request, body: ImageEditRequest, token_payload: Dict[str, Any] = Depends(require_token)):
	await _enforce_quota(request, token_payload)
	try:
		output = replicate.run(
			"google/nano-banana",
			input={"prompt": body.prompt, "image_input": [str(u) for u in body.image_input]},
		)
		return URLResponse(url=str(output.url()))
	except Exception as e:
		raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e)) 